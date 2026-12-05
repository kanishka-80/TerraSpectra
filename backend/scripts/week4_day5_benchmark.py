import os
import sys
import json
import time
import math
import socket
import platform
import statistics
import http.client
import subprocess
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor


ORIGIN = "http://127.0.0.1:5173"

PAYLOAD = {
    "dataset_id": "week4-day5-benchmark",
    "sensor_name": "AVIRIS-NG",
    "bounding_box": [80.2, 13.08, 80.21, 13.09],
    "max_tiles": 2,
}

checks = []


def check(name, condition):
    assert condition, f"FAIL: {name}"
    checks.append(name)
    print(f"PASS: {name}")


def request(port, method, path, body=None, headers=None):

    headers = {"Origin": ORIGIN, **(headers or {})}

    if isinstance(body, dict):
        body = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"

    start = time.perf_counter()

    connection = http.client.HTTPConnection(
        "127.0.0.1",
        port,
        timeout=10,
    )

    try:

        connection.request(
            method,
            path,
            body=body,
            headers=headers,
        )

        response = connection.getresponse()
        raw = response.read()

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        response_headers = {
            key.lower(): value
            for key, value in response.getheaders()
        }

        try:
            data = json.loads(raw)
        except ValueError:
            data = raw.decode(errors="replace")

        return (
            response.status,
            data,
            response_headers,
            elapsed,
            len(raw),
        )

    finally:
        connection.close()


def listener_process_id(port, launcher_pid):

    if os.name != "nt":
        return launcher_pid

    command = (
        f"$listener = @(Get-NetTCPConnection "
        f"-LocalAddress 127.0.0.1 -LocalPort {port} "
        "-State Listen -ErrorAction Stop | "
        "Select-Object -ExpandProperty OwningProcess -Unique); "
        "if ($listener.Count -ne 1) { throw 'Unexpected listener count' }; "
        "Get-CimInstance Win32_Process "
        '-Filter "ProcessId = $($listener[0])" | '
        "Select-Object ProcessId,ParentProcessId,CommandLine | "
        "ConvertTo-Json -Compress"
    )

    raw = subprocess.check_output(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            command,
        ],
        text=True,
        timeout=20,
    )

    record = json.loads(raw)

    pid = record["ProcessId"]
    parent = record["ParentProcessId"]
    command_line = record.get("CommandLine") or ""

    if pid != launcher_pid and parent != launcher_pid:
        raise RuntimeError(
            "Listener is not the expected temporary server."
        )

    if (
        "uvicorn" not in command_line.lower()
        or "backend.app.main:app" not in command_line
    ):
        raise RuntimeError("Unexpected listener process.")

    print("Launcher PID:", launcher_pid)
    print("Verified server PID:", pid)

    return pid


@contextmanager
def server(mode):

    env = os.environ.copy()

    env.update({
        "APP_ENV": "development",
        "DEBUG": "False",
        "INFERENCE_MODE": mode,
        "MODEL_ARTIFACT_PATH": "",
        "API_PREFIX": "/api/v1",
        "LOG_LEVEL": "INFO",
        "CORS_ALLOWED_ORIGINS": json.dumps([ORIGIN]),
        "MAX_ACTIVE_ANALYSES": "4",
        "MAX_ANALYSIS_REQUEST_BYTES": "65536",
        "MAX_ANALYSIS_RESPONSE_BYTES": "4194304",
    })

    if mode == "model":
        env.update({
            "MAX_TOTAL_PATCHES": "8",
            "MAX_BATCH_SIZE": "2",
            "MAX_CONCURRENT_EXECUTIONS": "1",
            "EXECUTION_TIMEOUT_SECONDS": "5.0",
        })

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    with tempfile.TemporaryFile() as log:

        process = subprocess.Popen(
            [
                sys.executable,
                "-m", "uvicorn",
                "backend.app.main:app",
                "--host", "127.0.0.1",
                "--port", str(port),
                "--no-access-log",
            ],
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )

        failed = False

        try:

            for _ in range(80):

                if process.poll() is not None:
                    raise RuntimeError("Server startup failed.")

                try:
                    if request(port, "GET", "/health")[0] == 200:
                        break
                except OSError:
                    time.sleep(0.25)

            else:
                raise RuntimeError("Server startup timed out.")

            server_pid = listener_process_id(
                port,
                process.pid,
            )

            yield port, server_pid

        except Exception:
            failed = True
            raise

        finally:

            if process.poll() is None:

                if os.name == "nt":
                    subprocess.run(
                        [
                            "taskkill",
                            "/PID", str(process.pid),
                            "/T", "/F",
                        ],
                        capture_output=True,
                        timeout=15,
                    )

                if process.poll() is None:
                    process.terminate()

                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

            if failed:
                log.seek(0)
                print(
                    log.read().decode(errors="replace")[-8000:]
                )

            print(f"{mode} temporary server stopped")


def process_resources(pid):

    if os.name != "nt":
        return None

    command = (
        f"Get-Process -Id {pid} | "
        "Select-Object WorkingSet64,PeakWorkingSet64,CPU | "
        "ConvertTo-Json -Compress"
    )

    try:

        result = subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command,
            ],
            text=True,
            timeout=15,
        )

        data = json.loads(result)

        return {
            "working_set_mib": round(
                data["WorkingSet64"] / 1048576, 2
            ),
            "peak_working_set_mib": round(
                data["PeakWorkingSet64"] / 1048576, 2
            ),
            "cpu_seconds": data["CPU"],
        }

    except (
        subprocess.SubprocessError,
        ValueError,
        KeyError,
    ):
        return None


def summarize(results, duration):

    latencies = sorted(item[3] for item in results)

    p95_index = math.ceil(
        0.95 * len(latencies)
    ) - 1

    return {
        "requests": len(results),
        "http_200": sum(
            item[0] == 200 for item in results
        ),
        "mean_ms": round(
            statistics.mean(latencies), 3
        ),
        "p50_ms": round(
            statistics.median(latencies), 3
        ),
        "p95_ms": round(latencies[p95_index], 3),
        "min_ms": round(min(latencies), 3),
        "max_ms": round(max(latencies), 3),
        "requests_per_second": round(
            len(results) / duration, 2
        ),
        "mean_response_bytes": round(
            statistics.mean(item[4] for item in results), 2
        ),
    }


def benchmark(port, method, path, payload=None):

    for _ in range(5):

        response = request(
            port, method, path, payload
        )

        assert response[0] == 200

    start = time.perf_counter()

    results = [
        request(port, method, path, payload)
        for _ in range(50)
    ]

    duration = time.perf_counter() - start

    assert all(item[0] == 200 for item in results)

    return summarize(results, duration), results[-1]


report = {
    "timestamp_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "environment": {
        "os": platform.system(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "logical_cpu_count": os.cpu_count(),
        "runtime": "mock",
        "resource_measurement_target": "verified server listener process",
        "access_logging": False,
        "application_log_level": "INFO",
    },
    "sequential_benchmarks": {},
}

print("========== LIVE MOCK INTEGRATION ==========")

with server("mock") as (port, pid):

    status, body, _, _, _ = request(
        port, "GET", "/health"
    )

    check("Health HTTP 200", status == 200)

    status, body, _, _, _ = request(
        port, "GET", "/api/v1/system/status"
    )

    check("Mock readiness HTTP 200", status == 200)

    check("Real inference disabled",
          body["real_inference_available"] is False)

    status, analysis, _, _, _ = request(
        port, "POST", "/api/v1/analyze", PAYLOAD
    )

    check("Mock analysis HTTP 200", status == 200)
    check("Mock provenance", analysis["_isMock"] is True)

    check("No fabricated features",
          analysis["data"]["features"] == [])

    check("No fabricated metrics",
          analysis["data"]["metrics"] is None)

    job_id = analysis["job_id"]

    status, job, _, _, _ = request(
        port, "GET", f"/api/v1/jobs/{job_id}"
    )

    check("Job retrieval HTTP 200", status == 200)
    check("Completed job state", job["status"] == "completed")
    check("Original result preserved", job["result"] == analysis)

    status, _, _, _, _ = request(
        port,
        "POST",
        "/api/v1/analyze",
        {
            **PAYLOAD,
            "bounding_box": [80.21, 13.09, 80.2, 13.08],
        },
    )

    check("Invalid bounding box rejected", status == 422)

    status, _, _, _, _ = request(
        port,
        "POST",
        "/api/v1/analyze",
        {"async_execution": True},
    )

    check("Unsupported async rejected", status == 422)

    status, _, _, _, _ = request(
        port, "GET", "/api/v1/jobs/unknown-valid-job"
    )

    check("Unknown job HTTP 404", status == 404)

    status, _, _, _, _ = request(
        port, "GET", "/api/v1/jobs/invalid%20job"
    )

    check("Malformed job HTTP 422", status == 422)

    status, _, _, _, _ = request(
        port,
        "POST",
        "/api/v1/analyze",
        b"x" * 65537,
        {"Content-Type": "application/json"},
    )

    check("Oversized request HTTP 413", status == 413)

    report["resources_before"] = process_resources(pid)

    print("========== SEQUENTIAL API BENCHMARKS ==========")

    scenarios = [
        ("health", "GET", "/health", None),
        ("system_status", "GET", "/api/v1/system/status", None),
        ("analyze", "POST", "/api/v1/analyze", PAYLOAD),
        ("predictions", "POST", "/api/v1/predictions", PAYLOAD),
    ]

    latest_job = job_id

    for name, method, route, payload in scenarios:

        stats, last = benchmark(
            port, method, route, payload
        )

        report["sequential_benchmarks"][name] = stats

        if name == "analyze":
            latest_job = last[1]["job_id"]

        print(name, json.dumps(stats))

    stats, _ = benchmark(
        port,
        "GET",
        f"/api/v1/jobs/{latest_job}",
    )

    report["sequential_benchmarks"]["job_retrieval"] = stats

    print("job_retrieval", json.dumps(stats))

    print("========== CONCURRENT API BENCHMARK ==========")

    def concurrent_request(index):

        return request(
            port,
            "POST",
            "/api/v1/analyze",
            {
                **PAYLOAD,
                "dataset_id": f"concurrent-benchmark-{index}",
            },
        )

    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=4) as pool:

        results = list(
            pool.map(concurrent_request, range(20))
        )

    duration = time.perf_counter() - start

    assert all(
        result[0] == 200 for result in results
    )

    report["concurrent_benchmark"] = {
        "workers": 4,
        **summarize(results, duration),
    }

    print(json.dumps(report["concurrent_benchmark"]))

    check("Concurrent analyses succeeded",
          len(results) == 20)

    check(
        "Concurrent job IDs unique",
        len({result[1]["job_id"] for result in results}) == 20,
    )

    report["resources_after"] = process_resources(pid)

    before = report["resources_before"]
    after = report["resources_after"]

    if before and after:
        report["working_set_change_mib"] = round(
            after["working_set_mib"]
            - before["working_set_mib"], 2
        )

        report["benchmark_cpu_seconds"] = round(
            after["cpu_seconds"]
            - before["cpu_seconds"], 3
        )

    print("========== RESOURCE MEASUREMENTS ==========")

    print("Before:", before)
    print("After:", after)

    print(
        "Working-set change MiB:",
        report.get("working_set_change_mib"),
    )

    print(
        "Process CPU seconds:",
        report.get("benchmark_cpu_seconds"),
    )

    check(
        "Backend healthy after benchmark",
        request(port, "GET", "/health")[0] == 200,
    )


print("========== UNAVAILABLE MODEL LIVE VERIFICATION ==========")

with server("model") as (port, pid):

    status, body, _, _, _ = request(
        port, "GET", "/api/v1/system/status"
    )

    check("Model-mode status available", status == 200)

    check("Model not falsely marked ready",
          body["model_ready"] is False)

    check("Mock fallback disabled",
          body["mock_available"] is False)

    check("Analysis unavailable without trained artifact",
          body["analysis_available"] is False)

    for endpoint in [
        "/api/v1/analyze",
        "/api/v1/predictions",
    ]:

        status, _, _, _, _ = request(
            port, "POST", endpoint, PAYLOAD
        )

        check(f"{endpoint} unavailable model HTTP 503",
              status == 503)

    check("Health preserved after unavailable-model requests",
          request(port, "GET", "/health")[0] == 200)


report["live_checks_passed"] = len(checks)

report["limitations"] = [
    "Mock API benchmark, not trained model inference.",
    "Local loopback HTTP measurements.",
    "Single Uvicorn process.",
    "Five warm-up requests per sequential scenario.",
    "Windows working set includes shared memory.",
    "Peak working set covers the server process lifetime.",
    "CPU time covers the measured server workload.",
    "No GPU memory or production deployment measurements.",
]

output = Path(
    "docs/backend/week4_day5_benchmark_results.json"
)

output.write_text(
    json.dumps(report, indent=2) + chr(10),
    encoding="utf-8",
)

print("========== FINAL BENCHMARK SUMMARY ==========")

print("Live checks passed:", len(checks))
print("Sequential measured requests: 250")
print("Concurrent measured requests: 20")
print("Benchmark saved:", output)
print("DAY 5 BENCHMARK AND LIVE VERIFICATION PASSED")
