
import json
import math
import platform
import statistics
import tracemalloc

from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient
from starlette.datastructures import State

from backend.app.core.config import settings
from backend.app.main import app

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)

from backend.app.services.model_adapter import (
    ModelAdapter,
)


WARMUP_REQUESTS = 5
MEASURED_REQUESTS = 50


PAYLOAD = {
    "dataset_id": "BENCHMARK_TEST_DATASET",
    "sensor_name": "TEST_SENSOR",
    "scene_id": "TEST_SCENE",
    "tile_id": "TEST_TILE",
    "bounding_box": [
        73.0,
        18.0,
        74.0,
        19.0,
    ],
    "crs": "EPSG:4326",
    "max_tiles": 1,
    "include_uncertainty": True,
}


def synthetic_executor(model, request, context):
    context.reserve_workload(
        tile_count=1,
        patch_count=8,
    )

    context.reserve_batch(8)

    return {
        "job_id": str(context.job_id),
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }


def spatial_fixture_executor(
    model,
    request,
    context,
):
    context.reserve_workload(
        tile_count=1,
        patch_count=8,
    )

    context.reserve_batch(8)

    predictions = []

    for index in range(8):
        predictions.append({
            "sample_index": index,
            "predicted_class_id": 0,
            "predicted_class_name": "healthy",
            "logits": [1.38629436112, 0.0],
            "probabilities": {
                "healthy": 0.8,
                "stressed": 0.2,
            },
            "confidence": 0.8,
            "uncertainty": 0.2,
            "geospatial_metadata": {
                "scene_id": request.scene_id,
                "tile_id": request.tile_id,
                "patch_id": f"TEST_PATCH_{index}",
                "crs": "EPSG:4326",
                "source_crs": "EPSG:4326",
                "coordinates_verified": True,
                "center_coords": [
                    73.5 + index * 0.01,
                    18.5,
                ],
            },
        })

    return {
        "job_id": str(context.job_id),
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
        "model_name": "FABRICATED_BENCHMARK_FIXTURE",
        "model_version": "TEST_ONLY",
        "device": "cpu",
        "labels_confirmed": False,
        "dominant_predicted_class": "healthy",
        "class_distribution": {
            "healthy": 1.0,
            "stressed": 0.0,
        },
        "mean_confidence": 0.8,
        "mean_uncertainty": 0.2,
        "predictions": predictions,
    }


def percentile_95(values):
    ordered = sorted(values)

    index = math.ceil(
        len(ordered) * 0.95
    ) - 1

    return ordered[index]


def measure(client, name):
    endpoint = (
        f"{settings.API_PREFIX}/predictions"
    )

    for _ in range(WARMUP_REQUESTS):
        response = client.post(
            endpoint,
            json=PAYLOAD,
        )

        response.raise_for_status()

    latencies = []
    response_sizes = []
    failed_requests = 0

    # Latency is measured without tracemalloc overhead.
    start = perf_counter()

    for _ in range(MEASURED_REQUESTS):
        request_start = perf_counter()

        response = client.post(
            endpoint,
            json=PAYLOAD,
        )

        elapsed = (
            perf_counter() - request_start
        ) * 1000

        latencies.append(elapsed)

        response_sizes.append(
            len(response.content)
        )

        if response.status_code != 200:
            failed_requests += 1

    total_seconds = perf_counter() - start

    # Separate allocation measurement.
    tracemalloc.start()

    try:
        for _ in range(MEASURED_REQUESTS):
            response = client.post(
                endpoint,
                json=PAYLOAD,
            )

            response.raise_for_status()

        current, peak = (
            tracemalloc.get_traced_memory()
        )

    finally:
        tracemalloc.stop()

    result = {
        "scenario": name,
        "warmup_requests": WARMUP_REQUESTS,
        "latency_requests": MEASURED_REQUESTS,
        "memory_requests": MEASURED_REQUESTS,
        "failed_latency_requests": failed_requests,
        "minimum_latency_ms": round(
            min(latencies), 3
        ),
        "maximum_latency_ms": round(
            max(latencies), 3
        ),
        "average_latency_ms": round(
            statistics.mean(latencies), 3
        ),
        "median_latency_ms": round(
            statistics.median(latencies), 3
        ),
        "p95_latency_ms": round(
            percentile_95(latencies), 3
        ),
        "python_current_allocations_mib": round(
            current / (1024 ** 2), 3
        ),
        "python_peak_allocations_mib": round(
            peak / (1024 ** 2), 3
        ),
        "average_response_bytes": round(
            statistics.mean(response_sizes), 2
        ),
        "successful_requests_per_second": round(
            (
                MEASURED_REQUESTS - failed_requests
            ) / total_seconds,
            3,
        ),
    }

    if failed_requests:
        raise RuntimeError(
            f"Benchmark failed: {result}"
        )

    return result


def main():
    original_state = app.state
    original_mode = settings.INFERENCE_MODE
    original_artifact = settings.MODEL_ARTIFACT_PATH
    original_limits_method = (
        type(settings).get_execution_limits
    )

    limits = ExecutionLimitsSchema(
        max_tiles=10,
        max_total_patches=32,
        max_batch_size=8,
        max_concurrent_executions=1,
        timeout_seconds=10.0,
    )

    results = []

    try:
        app.state = State()

        settings.INFERENCE_MODE = "mock"
        settings.MODEL_ARTIFACT_PATH = None

        type(settings).get_execution_limits = (
            lambda self: limits
        )

        with TestClient(app) as client:
            results.append(
                measure(client, "MOCK_ONLY")
            )

        app.state = State()
        settings.INFERENCE_MODE = "model"

        with TemporaryDirectory() as directory:
            artifact = (
                Path(directory)
                / "synthetic_benchmark.txt"
            )

            artifact.write_text(
                "Benchmark fixture only",
                encoding="utf-8",
            )

            with TestClient(app) as client:
                original_adapter = (
                    app.state.model_adapter
                )

                try:
                    for name, executor in [
                        (
                            "BOUNDED_SYNTHETIC",
                            synthetic_executor,
                        ),
                        (
                            "FABRICATED_SPATIAL_FIXTURE",
                            spatial_fixture_executor,
                        ),
                    ]:
                        adapter = ModelAdapter(
                            artifact_path=str(artifact),
                            device="cpu",
                            loader=(
                                lambda path, device:
                                object()
                            ),
                            bounded_executor=executor,
                        )

                        try:
                            if not adapter.initialize():
                                raise RuntimeError(
                                    "Fixture initialization failed."
                                )

                            app.state.model_adapter = (
                                adapter
                            )

                            # Local benchmark only.
                            app.state.real_inference_available = (
                                True
                            )

                            results.append(
                                measure(client, name)
                            )

                        finally:
                            app.state.real_inference_available = (
                                False
                            )

                            adapter.shutdown()

                finally:
                    app.state.model_adapter = (
                        original_adapter
                    )

    finally:
        app.state = original_state

        settings.INFERENCE_MODE = original_mode

        settings.MODEL_ARTIFACT_PATH = (
            original_artifact
        )

        type(settings).get_execution_limits = (
            original_limits_method
        )

    report = {
        "benchmark_type": (
            "LOCAL_TESTCLIENT_FIXTURE_ONLY"
        ),
        "actual_ml_inference": False,
        "python_version": (
            platform.python_version()
        ),
        "platform": platform.platform(),
        "results": results,
        "limitations": [
            "No trained model checkpoint used.",
            "No real raster or tensor processing.",
            "No network or browser latency measured.",
            "Memory represents traced Python allocations.",
            "No GPU or native tensor memory measured.",
            "Sequential requests only.",
            "No production performance claims.",
        ],
    }

    print("\n=== BENCHMARK RESULTS ===")

    print(
        json.dumps(
            report,
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
