
import pytest

from starlette.datastructures import State

from backend.app.core.execution_readiness import (
    execution_limits_configured,
    bounded_execution_available,
    bounded_model_execution_available,
)

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)

from backend.app.services.bounded_execution import (
    BoundedExecutionService,
)

from backend.app.services.model_adapter import (
    ModelAdapter,
)


@pytest.fixture
def ready_runtime(tmp_path):
    artifact = tmp_path / "synthetic_artifact.txt"

    artifact.write_text(
        "Test fixture only",
        encoding="utf-8",
    )

    limits = ExecutionLimitsSchema(
        max_tiles=10,
        max_total_patches=32,
        max_batch_size=8,
        max_concurrent_executions=1,
        timeout_seconds=10.0,
    )

    adapter = ModelAdapter(
        artifact_path=str(artifact),
        device="cpu",
        loader=lambda path, device: object(),
        bounded_executor=lambda model, request, context: {},
    )

    assert adapter.initialize() is True

    runtime = State()

    runtime.startup_completed = True
    runtime.inference_mode = "model"
    runtime.real_inference_available = True
    runtime.execution_limits = limits
    runtime.bounded_execution_service = (
        BoundedExecutionService(limits)
    )
    runtime.model_adapter = adapter

    try:
        yield runtime
    finally:
        adapter.shutdown()


def test_empty_runtime():
    runtime = State()

    assert execution_limits_configured(runtime) is False
    assert bounded_execution_available(runtime) is False
    assert bounded_model_execution_available(runtime) is False


def test_fully_configured_runtime(ready_runtime):
    assert execution_limits_configured(
        ready_runtime
    ) is True

    assert bounded_execution_available(
        ready_runtime
    ) is True

    assert bounded_model_execution_available(
        ready_runtime
    ) is True


@pytest.mark.parametrize(
    "field,value",
    [
        ("startup_completed", False),
        ("startup_completed", 1),
        ("inference_mode", "mock"),
        ("inference_mode", None),
        ("real_inference_available", False),
        ("real_inference_available", 1),
        ("execution_limits", None),
        ("execution_limits", {}),
        ("bounded_execution_service", None),
        ("bounded_execution_service", object()),
        ("model_adapter", None),
        ("model_adapter", object()),
    ],
)
def test_readiness_gate_rejects_invalid_state(
    ready_runtime,
    field,
    value,
):
    setattr(ready_runtime, field, value)

    assert bounded_model_execution_available(
        ready_runtime
    ) is False


def test_shutdown_adapter_not_ready(ready_runtime):
    ready_runtime.model_adapter.shutdown()

    assert bounded_model_execution_available(
        ready_runtime
    ) is False


def test_resources_do_not_imply_model_readiness(
    ready_runtime,
):
    ready_runtime.real_inference_available = False

    assert execution_limits_configured(
        ready_runtime
    ) is True

    assert bounded_execution_available(
        ready_runtime
    ) is True

    assert bounded_model_execution_available(
        ready_runtime
    ) is False


def test_readiness_recovery(ready_runtime):
    ready_runtime.real_inference_available = False

    assert not bounded_model_execution_available(
        ready_runtime
    )

    ready_runtime.real_inference_available = True

    assert bounded_model_execution_available(
        ready_runtime
    )
