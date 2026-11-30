
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import sleep
from uuid import uuid4

import pytest

from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.schemas.execution import ExecutionLimitsSchema
from backend.app.services.bounded_execution import BoundedExecutionService
from backend.app.services.inference_exceptions import ExecutionCapacityError


@pytest.fixture
def limits():
    return ExecutionLimitsSchema(
        max_tiles=3,
        max_total_patches=32,
        max_batch_size=8,
        max_concurrent_executions=1,
        timeout_seconds=10.0,
    )


@pytest.fixture
def service(limits):
    return BoundedExecutionService(limits)


@pytest.fixture
def request_data():
    return AnalysisRequestSchema(
        dataset_id="SYNTHETIC_TEST",
        sensor_name="TEST_SENSOR",
        max_tiles=3,
    )


def synthetic_result(context):
    return {
        "job_id": str(context.job_id),
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }


def valid_executor(request, context):
    context.reserve_workload(
        tile_count=1,
        patch_count=8,
    )
    context.reserve_batch(8)
    return synthetic_result(context)


def test_successful_execution(service, request_data):
    outcome = service.execute(
        request_data,
        executor=valid_executor,
    )

    assert outcome.job.status == "completed"
    assert outcome.job.progress == 1.0
    assert outcome.workload.tile_count == 1
    assert outcome.workload.patch_count == 8
    assert outcome.batch_count == 1
    assert outcome.submitted_patch_count == 8
    assert outcome.result["job_id"] == str(outcome.job.job_id)
    assert outcome.result["is_mock"] is True


def test_exact_resource_boundaries(service, request_data):
    def executor(request, context):
        context.reserve_workload(
            tile_count=3,
            patch_count=32,
        )

        for _ in range(4):
            context.reserve_batch(8)

        return synthetic_result(context)

    outcome = service.execute(
        request_data,
        executor=executor,
    )

    assert outcome.job.status == "completed"
    assert outcome.workload.tile_count == 3
    assert outcome.submitted_patch_count == 32
    assert outcome.batch_count == 4


@pytest.mark.parametrize(
    "case",
    [
        "tile_overflow",
        "patch_overflow",
        "batch_overflow",
        "unreserved_submission",
    ],
)
def test_resource_limits(service, request_data, case):
    def executor(request, context):
        if case == "tile_overflow":
            context.reserve_workload(
                tile_count=2,
                patch_count=8,
            )
            context.reserve_workload(
                tile_count=2,
                patch_count=8,
            )

        elif case == "patch_overflow":
            context.reserve_workload(
                tile_count=1,
                patch_count=24,
            )
            context.reserve_workload(
                tile_count=1,
                patch_count=9,
            )

        elif case == "batch_overflow":
            context.reserve_workload(
                tile_count=1,
                patch_count=16,
            )
            context.reserve_batch(9)

        elif case == "unreserved_submission":
            context.reserve_workload(
                tile_count=1,
                patch_count=8,
            )
            context.reserve_batch(8)
            context.reserve_batch(1)

        return synthetic_result(context)

    outcome = service.execute(
        request_data,
        executor=executor,
    )

    assert outcome.job.status == "failed"
    assert outcome.job.error.code == "EXECUTION_LIMIT_EXCEEDED"
    assert outcome.result is None

    recovery = service.execute(
        request_data,
        executor=valid_executor,
    )

    assert recovery.job.status == "completed"


@pytest.mark.parametrize(
    "case",
    [
        "wrong_job_id",
        "missing_job_id",
        "invalid_mock_flag",
        "nested_nan",
        "incomplete_workload",
    ],
)
def test_invalid_outputs(service, request_data, case):
    def executor(request, context):
        context.reserve_workload(
            tile_count=1,
            patch_count=8,
        )

        if case != "incomplete_workload":
            context.reserve_batch(8)

        result = synthetic_result(context)

        if case == "wrong_job_id":
            result["job_id"] = str(uuid4())

        elif case == "missing_job_id":
            result.pop("job_id")

        elif case == "invalid_mock_flag":
            result["is_mock"] = False

        elif case == "nested_nan":
            result["extra"] = {
                "value": float("nan")
            }

        return result

    outcome = service.execute(
        request_data,
        executor=executor,
    )

    assert outcome.job.status == "failed"
    assert outcome.job.error.code == "INVALID_PREDICTION_OUTPUT"
    assert outcome.result is None


def test_cooperative_deadline(limits, request_data):
    timeout_limits = limits.model_copy(
        update={"timeout_seconds": 0.2}
    )

    service = BoundedExecutionService(timeout_limits)

    def executor(request, context):
        context.reserve_workload(
            tile_count=1,
            patch_count=8,
        )
        context.reserve_batch(8)

        sleep(0.4)

        return synthetic_result(context)

    outcome = service.execute(
        request_data,
        executor=executor,
    )

    assert outcome.job.status == "failed"
    assert outcome.job.error.code == "EXECUTION_TIMEOUT"
    assert outcome.result is None

    recovery = service.execute(
        request_data,
        executor=valid_executor,
    )

    assert recovery.job.status == "completed"


def test_concurrent_capacity(service, request_data):
    entered = Event()
    release = Event()

    def blocking_executor(request, context):
        entered.set()

        if not release.wait(timeout=5):
            raise RuntimeError("Test synchronization failed.")

        return valid_executor(request, context)

    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(
            service.execute,
            request_data,
            executor=blocking_executor,
        )

        try:
            assert entered.wait(timeout=3)

            with pytest.raises(ExecutionCapacityError):
                service.execute(
                    request_data,
                    executor=valid_executor,
                )

        finally:
            release.set()

        outcome = future.result(timeout=5)

    assert outcome.job.status == "completed"

    recovery = service.execute(
        request_data,
        executor=valid_executor,
    )

    assert recovery.job.status == "completed"


def test_context_cleanup(service, request_data):
    contexts = []

    def executor(request, context):
        contexts.append(context)
        return valid_executor(request, context)

    first = service.execute(
        request_data,
        executor=executor,
    )

    second = service.execute(
        request_data,
        executor=executor,
    )

    assert first.job.status == "completed"
    assert second.job.status == "completed"
    assert first.job.job_id != second.job.job_id

    for context in contexts:
        with pytest.raises(RuntimeError):
            context.check_active()


def test_unexpected_failure_recovery(service, request_data):
    def executor(request, context):
        raise RuntimeError("PRIVATE_INTERNAL_INFORMATION")

    outcome = service.execute(
        request_data,
        executor=executor,
    )

    assert outcome.job.status == "failed"
    assert outcome.job.error.code == "INTERNAL_SERVER_ERROR"
    assert outcome.result is None

    assert (
        "PRIVATE_INTERNAL_INFORMATION"
        not in outcome.job.error.message
    )

    recovery = service.execute(
        request_data,
        executor=valid_executor,
    )

    assert recovery.job.status == "completed"
