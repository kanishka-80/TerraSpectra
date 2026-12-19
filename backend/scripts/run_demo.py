import argparse
import json
import os
import re
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from uuid import uuid4

import httpx
import uvicorn
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "backend" / "demo.env.example"

ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

PAYLOAD = {
    "dataset_id": "AVIRIS_CHENNAI_RICE_01",
    "sensor_name": "AVIRIS-NG",
    "bounding_box": [80.2, 13.08, 80.215, 13.095],
    "crs": "EPSG:4326",
    "max_tiles": 3,
    "include_uncertainty": True,
    "async_execution": False,
}


def configure_demo():
    profile = dotenv_values(
        PROFILE,
        interpolate=False,
    )

    required = {
        "APP_ENV": "development",
        "DEBUG": "False",
        "API_PREFIX": "/api/v1",
        "INFERENCE_MODE": "mock",
        "MODEL_DEVICE": "cpu",
        "MAX_ANALYSIS_REQUEST_BYTES": "65536",
        "MAX_ANALYSIS_RESPONSE_BYTES": "4194304",
        "MAX_ACTIVE_ANALYSES": "4",
    }

    for key, value in required.items():
        if profile.get(key) != value:
            raise RuntimeError(
                f"Unsafe or invalid demo setting: {key}"
            )

    if json.loads(
        profile.get("CORS_ALLOWED_ORIGINS", "[]")
    ) != ORIGINS:
        raise RuntimeError("Invalid demonstration origins.")

    template = (ROOT / ".env.example").read_text(
        encoding="utf-8-sig"
    )

    known_keys = set(
        re.findall(
            r"^\s*(?:#\s*)?([A-Z][A-Z0-9_]*)=",
            template,
            re.MULTILINE,
        )
    )

    known_keys.update({
        "MODEL_ARTIFACT_PATH",
        "MAX_TOTAL_PATCHES",
        "MAX_BATCH_SIZE",
        "MAX_CONCURRENT_EXECUTIONS",
        "EXECUTION_TIMEOUT_SECONDS",
    })

    forbidden = {
        "MODEL_ARTIFACT_PATH",
        "MAX_TOTAL_PATCHES",
        "MAX_BATCH_SIZE",
        "MAX_CONCURRENT_EXECUTIONS",
        "EXECUTION_TIMEOUT_SECONDS",
    }

    if forbidden.intersection(profile):
        raise RuntimeError(
            "Model resources must not be configured in demo mode."
        )

    if set(profile) - known_keys:
        raise RuntimeError("Unknown demo configuration key.")

    for key in known_keys:
        os.environ.pop(key, None)

    for key, value in profile.items():
        if value is None:
            raise RuntimeError(f"Missing demo value: {key}")

        os.environ[key] = value


def verify_application(app, settings):
    checks = []

    def check(name, condition):
        if not condition:
            raise AssertionError(f"FAIL: {name}")

        checks.append(name)
        print(f"PASS: {name}", flush=True)

    check(
        "Development profile with debug disabled",
        settings.APP_ENV == "development"
        and settings.DEBUG is False,
    )

    check(
        "Mock-only configuration isolated",
        settings.INFERENCE_MODE == "mock"
        and settings.MODEL_ARTIFACT_PATH is None
        and settings.get_execution_limits() is None,
    )

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(128)

        port = listener.getsockname()[1]

        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=port,
                workers=1,
                log_level="warning",
                access_log=False,
            )
        )

        worker = threading.Thread(
            target=server.run,
            kwargs={"sockets": [listener]},
            daemon=True,
        )

        worker.start()

        try:
            deadline = time.monotonic() + 20

            while not server.started:
                if not worker.is_alive():
                    raise RuntimeError("Demo server stopped unexpectedly.")

                if time.monotonic() >= deadline:
                    raise RuntimeError("Demo startup timed out.")

                time.sleep(0.1)

            check("Clean local server startup", server.started)

            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}",
                timeout=10,
                trust_env=False,
            ) as client:

                health = client.get("/health")

                check("Health HTTP 200", health.status_code == 200)
                check("Application healthy", health.json()["status"] == "healthy")

                readiness = client.get("/api/v1/system/status")

                check("Readiness HTTP 200", readiness.status_code == 200)

                status = readiness.json()

                check("Startup completed", status["startup_completed"] is True)

                check(
                    "Mock adapter active",
                    status["active_adapter"] == "mock"
                    and status["_isMock"] is True,
                )

                check(
                    "Real inference not falsely advertised",
                    status["model_ready"] is False
                    and status["real_inference_available"] is False,
                )

                check(
                    "Mock analysis available",
                    status["analysis_available"] is True,
                )

                openapi = client.get("/openapi.json")

                check("OpenAPI available", openapi.status_code == 200)

                check(
                    "Demo endpoint contract available",
                    {
                        "/health",
                        "/api/v1/status",
                        "/api/v1/system/status",
                        "/api/v1/analyze",
                        "/api/v1/predictions",
                        "/api/v1/jobs/{job_id}",
                    }.issubset(openapi.json()["paths"]),
                )

                check(
                    "Swagger UI available",
                    client.get("/docs").status_code == 200,
                )

                response = client.post(
                    "/api/v1/analyze",
                    json=PAYLOAD,
                    headers={"Origin": ORIGINS[1]},
                )

                check("Analysis HTTP 200", response.status_code == 200)

                body = response.json()

                check(
                    "Mock prediction provenance",
                    body["_isMock"] is True
                    and body["_isSampleFixture"] is False
                    and body["data"]["prediction_type"] == "MOCK_ONLY",
                )

                check("No fabricated features", body["data"]["features"] == [])
                check("No fabricated metrics", body["data"]["metrics"] is None)

                check(
                    "Request ID available",
                    bool(response.headers.get("X-Request-ID")),
                )

                check(
                    "Frontend origin explicitly allowed",
                    response.headers.get(
                        "Access-Control-Allow-Origin"
                    ) == ORIGINS[1],
                )

                job = client.get(
                    f"/api/v1/jobs/{body['job_id']}"
                )

                check("Job retrieval HTTP 200", job.status_code == 200)

                result = job.json()

                check(
                    "Completed job identity and progress",
                    result["job_id"] == body["job_id"]
                    and result["status"] == "completed"
                    and result["progress"] == 1.0
                    and result["error"] is None,
                )

                check(
                    "Original response preserved",
                    result["result"] == body,
                )

                invalid = client.post(
                    "/api/v1/analyze",
                    json={
                        **PAYLOAD,
                        "bounding_box": [81, 14, 80, 13],
                    },
                )

                check(
                    "Invalid bounding box rejected",
                    invalid.status_code == 422,
                )

                invalid_async = client.post(
                    "/api/v1/analyze",
                    json={
                        **PAYLOAD,
                        "async_execution": True,
                    },
                )

                check(
                    "Unsupported asynchronous execution rejected",
                    invalid_async.status_code == 422,
                )

                check(
                    "Unknown job safely rejected",
                    client.get(
                        f"/api/v1/jobs/{uuid4()}"
                    ).status_code == 404,
                )

                for origin in ORIGINS:
                    preflight = client.options(
                        "/api/v1/analyze",
                        headers={
                            "Origin": origin,
                            "Access-Control-Request-Method": "POST",
                            "Access-Control-Request-Headers": "content-type",
                        },
                    )

                    check(
                        f"Allowed CORS preflight: {origin}",
                        preflight.status_code == 200
                        and preflight.headers.get(
                            "Access-Control-Allow-Origin"
                        ) == origin,
                    )

                denied = client.options(
                    "/api/v1/analyze",
                    headers={
                        "Origin": "https://unauthorized.example.com",
                        "Access-Control-Request-Method": "POST",
                    },
                )

                check(
                    "Unauthorized CORS origin rejected",
                    denied.status_code == 400
                    and "Access-Control-Allow-Origin" not in denied.headers,
                )

                legacy_payload = {
                    key: value
                    for key, value in PAYLOAD.items()
                    if key != "async_execution"
                }

                legacy = client.post(
                    "/api/v1/predictions",
                    json=legacy_payload,
                )

                check(
                    "Legacy predictions operational",
                    legacy.status_code == 200,
                )

                check(
                    "Backend healthy after demonstration",
                    client.get("/health").status_code == 200,
                )

        finally:
            server.should_exit = True
            worker.join(timeout=15)

            if worker.is_alive():
                raise RuntimeError("Demo server shutdown timed out.")

        check("Temporary demo server stopped", not worker.is_alive())

    return {
        "profile": "local_mock_demo",
        "python_version": sys.version.split()[0],
        "workers": 1,
        "host": "127.0.0.1",
        "real_model_verified": False,
        "checks_passed": len(checks),
        "checks": checks,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--report", type=Path)

    args = parser.parse_args()

    if not 1024 <= args.port <= 65535:
        parser.error("Port must be between 1024 and 65535.")

    if args.report and not args.verify:
        parser.error("--report requires --verify.")

    report = args.report.resolve() if args.report else None

    original_directory = Path.cwd()

    with tempfile.TemporaryDirectory(
        prefix="terraspectra-demo-"
    ) as directory:

        try:
            configure_demo()

            os.chdir(directory)
            sys.path.insert(0, str(ROOT))

            from backend.app.main import app
            from backend.app.core.config import settings

            if (
                settings.INFERENCE_MODE != "mock"
                or settings.DEBUG
                or settings.MODEL_ARTIFACT_PATH is not None
                or settings.APP_ENV != "development"
            ):
                raise RuntimeError("Unsafe demo configuration.")

            if args.verify:
                result = verify_application(app, settings)

                if report:
                    report.write_text(
                        json.dumps(result, indent=2) + "\n",
                        encoding="utf-8",
                    )

                print("\n========== FINAL DEMO VERIFICATION ==========")
                print("Checks passed:", result["checks_passed"])
                print("DAY 6 DEMO VERIFICATION PASSED")

            else:
                print("Starting TerraSpectra mock-only demonstration")
                print(f"API: http://127.0.0.1:{args.port}")
                print(f"Swagger: http://127.0.0.1:{args.port}/docs")

                uvicorn.run(
                    app,
                    host="127.0.0.1",
                    port=args.port,
                    workers=1,
                    reload=False,
                )

        finally:
            os.chdir(original_directory)


if __name__ == "__main__":
    main()
