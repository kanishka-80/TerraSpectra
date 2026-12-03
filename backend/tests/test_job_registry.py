from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from backend.app.schemas.frontend import (
    FrontendJobStatusSchema,
    FrontendPredictionResponseSchema,
)

from backend.app.services import job_registry as registry_module

from backend.app.services.job_registry import JobRegistry


FIXED_TIME = datetime(
    2026, 12, 18, 12, 0, 0,
    tzinfo=timezone.utc,
)


def make_job(
    job_id=None,
    *,
    padding="",
    created_at=FIXED_TIME,
    updated_at=FIXED_TIME,
):

    job_id = job_id or str(uuid4())

    response = FrontendPredictionResponseSchema(
        status="success",
        timestamp=updated_at,
        job_id=job_id,
        is_mock=True,
        is_sample_fixture=False,
        message="Simulated test result.",
        data={
            "job_id": job_id,
            "prediction_type": "MOCK_ONLY",
            "is_mock": True,
            "inference_status": "simulated",
            "features": [],
            "metrics": None,
            "metadata": {
                "dataset_id": "registry-unit-test",
                "padding": padding,
            },
        },
    )

    return FrontendJobStatusSchema(
        job_id=job_id,
        created_at=created_at,
        updated_at=updated_at,
        result=response,
    )


def serialized_size(job):

    return len(
        job.model_dump_json(
            by_alias=True
        ).encode("utf-8")
    )


@pytest.fixture
def clock(monkeypatch):

    state = {"now": 1000.0}

    monkeypatch.setattr(
        registry_module,
        "monotonic",
        lambda: state["now"],
    )

    return state


# =====================================================
# 01. REGISTRY INITIALIZATION
# =====================================================


def test_registry_initial_state():

    registry = JobRegistry()

    assert registry.job_count == 0
    assert registry.total_bytes == 0


def test_registry_custom_configuration():

    registry = JobRegistry(
        max_jobs=5,
        ttl_seconds=60,
        max_job_bytes=4096,
        max_total_bytes=8192,
    )

    assert registry.job_count == 0
    assert registry.total_bytes == 0

    assert registry.store(make_job()) is True


# =====================================================
# 02. CONFIGURATION VALIDATION
# =====================================================


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_jobs": 0},
        {"max_jobs": True},
        {"max_job_bytes": -1},
        {"max_total_bytes": 0},
        {"ttl_seconds": 0},
        {"ttl_seconds": float("inf")},
        {"ttl_seconds": True},
        {
            "max_job_bytes": 4096,
            "max_total_bytes": 2048,
        },
    ],
)
def test_invalid_registry_configuration(kwargs):

    with pytest.raises(ValueError):

        JobRegistry(**kwargs)


# =====================================================
# 03. STORAGE AND RETRIEVAL
# =====================================================


def test_store_and_retrieve_completed_job():

    registry = JobRegistry()

    job = make_job()

    assert registry.store(job) is True

    stored = registry.get(job.job_id)

    assert stored is not None

    assert stored.model_dump(
        mode="json",
        by_alias=True,
    ) == job.model_dump(
        mode="json",
        by_alias=True,
    )

    assert stored.status == "completed"
    assert stored.progress == 1.0
    assert stored.error is None


def test_serialized_byte_accounting():

    registry = JobRegistry()

    first = make_job()
    second = make_job()

    assert registry.store(first)
    assert registry.store(second)

    assert registry.job_count == 2

    assert registry.total_bytes == (
        serialized_size(first)
        + serialized_size(second)
    )


def test_unknown_job_returns_none():

    registry = JobRegistry()

    assert registry.get("unknown-job") is None

    assert registry.job_count == 0


# =====================================================
# 04. DUPLICATE PROTECTION
# =====================================================


def test_duplicate_job_does_not_overwrite_result():

    registry = JobRegistry()

    original = make_job(
        padding="original"
    )

    duplicate = make_job(
        job_id=original.job_id,
        padding="replacement",
    )

    assert registry.store(original) is True

    original_bytes = registry.total_bytes

    assert registry.store(duplicate) is False

    assert registry.job_count == 1

    assert registry.total_bytes == original_bytes

    stored = registry.get(original.job_id)

    assert stored.result.data[
        "metadata"
    ]["padding"] == "original"


# =====================================================
# 05. JOB IDENTITY AND TYPE VALIDATION
# =====================================================


def test_invalid_job_type_rejected():

    registry = JobRegistry()

    with pytest.raises(TypeError):

        registry.store(
            {"job_id": "invalid"}
        )

    assert registry.job_count == 0


@pytest.mark.parametrize(
    "mismatch_location",
    [
        "response",
        "data",
    ],
)
def test_mismatched_job_identifier_rejected(
    mismatch_location,
):

    registry = JobRegistry()

    job = make_job()

    if mismatch_location == "response":

        result = job.result.model_copy(
            update={
                "job_id": "different-response-id"
            }
        )

    else:

        result = job.result.model_copy(
            update={
                "data": {
                    **job.result.data,
                    "job_id": "different-data-id",
                }
            }
        )

    invalid_job = job.model_copy(
        update={"result": result}
    )

    with pytest.raises(
        ValueError,
        match="Job identifier mismatch",
    ):

        registry.store(invalid_job)

    assert registry.job_count == 0


# =====================================================
# 06. TIMESTAMP ORDERING
# =====================================================


def test_updated_at_cannot_precede_created_at():

    registry = JobRegistry()

    job = make_job(
        created_at=FIXED_TIME,
        updated_at=(
            FIXED_TIME - timedelta(seconds=1)
        ),
    )

    with pytest.raises(
        ValueError,
        match="Job update cannot precede creation",
    ):

        registry.store(job)

    assert registry.job_count == 0


# =====================================================
# 07. TTL EXPIRATION
# =====================================================


def test_job_available_before_ttl_expiration(clock):

    registry = JobRegistry(
        ttl_seconds=30,
    )

    job = make_job()

    assert registry.store(job)

    clock["now"] += 29

    assert registry.get(job.job_id) is not None

    assert registry.job_count == 1


def test_job_removed_at_ttl_boundary(clock):

    registry = JobRegistry(
        ttl_seconds=30,
    )

    job = make_job()

    assert registry.store(job)

    clock["now"] += 30

    assert registry.get(job.job_id) is None

    assert registry.job_count == 0

    assert registry.total_bytes == 0


# =====================================================
# 08. FIFO EVICTION
# =====================================================


def test_oldest_job_evicted_at_capacity():

    registry = JobRegistry(
        max_jobs=2,
    )

    first = make_job()
    second = make_job()
    third = make_job()

    assert registry.store(first)
    assert registry.store(second)
    assert registry.store(third)

    assert registry.job_count == 2

    assert registry.get(first.job_id) is None

    assert registry.get(second.job_id) is not None

    assert registry.get(third.job_id) is not None


def test_retrieval_does_not_change_fifo_order():

    registry = JobRegistry(
        max_jobs=2,
    )

    first = make_job()
    second = make_job()
    third = make_job()

    assert registry.store(first)
    assert registry.store(second)

    assert registry.get(first.job_id) is not None

    assert registry.store(third)

    assert registry.get(first.job_id) is None

    assert registry.get(second.job_id) is not None

    assert registry.get(third.job_id) is not None


# =====================================================
# 09. INDIVIDUAL PAYLOAD LIMIT
# =====================================================


def test_oversized_job_rejected_without_eviction():

    small_job = make_job()

    oversized_job = make_job(
        padding="x" * 10000,
    )

    limit = serialized_size(small_job)

    registry = JobRegistry(
        max_job_bytes=limit,
        max_total_bytes=limit * 2,
    )

    assert registry.store(small_job) is True

    assert registry.store(oversized_job) is False

    assert registry.job_count == 1

    assert registry.total_bytes == limit

    assert registry.get(
        small_job.job_id
    ) is not None

    assert registry.get(
        oversized_job.job_id
    ) is None


# =====================================================
# 10. TOTAL STORAGE LIMIT
# =====================================================


def test_total_storage_limit_evicts_oldest_job():

    first = make_job()
    second = make_job()

    limit = max(
        serialized_size(first),
        serialized_size(second),
    )

    registry = JobRegistry(
        max_jobs=10,
        max_job_bytes=limit,
        max_total_bytes=limit,
    )

    assert registry.store(first)

    assert registry.store(second)

    assert registry.job_count == 1

    assert registry.get(first.job_id) is None

    assert registry.get(second.job_id) is not None

    assert registry.total_bytes == (
        serialized_size(second)
    )

    assert registry.total_bytes <= limit


# =====================================================
# 11. RESULT ISOLATION
# =====================================================


def test_original_object_mutation_does_not_change_storage():

    registry = JobRegistry()

    job = make_job(
        padding="original"
    )

    assert registry.store(job)

    job.result.data[
        "metadata"
    ]["padding"] = "modified"

    stored = registry.get(job.job_id)

    assert stored.result.data[
        "metadata"
    ]["padding"] == "original"


def test_retrieved_object_mutation_does_not_change_storage():

    registry = JobRegistry()

    job = make_job(
        padding="original"
    )

    assert registry.store(job)

    first_copy = registry.get(job.job_id)

    first_copy.result.data[
        "metadata"
    ]["padding"] = "modified"

    second_copy = registry.get(job.job_id)

    assert second_copy.result.data[
        "metadata"
    ]["padding"] == "original"

    assert first_copy is not second_copy


# =====================================================
# 12. CONCURRENT ACCESS
# =====================================================


def test_concurrent_unique_job_storage():

    registry = JobRegistry(
        max_jobs=100,
    )

    jobs = [
        make_job()
        for _ in range(50)
    ]

    with ThreadPoolExecutor(
        max_workers=8,
    ) as executor:

        results = list(
            executor.map(
                registry.store,
                jobs,
            )
        )

    assert all(results)

    assert registry.job_count == 50

    assert registry.total_bytes == sum(
        serialized_size(job)
        for job in jobs
    )

    for job in jobs:

        assert registry.get(
            job.job_id
        ) is not None


def test_concurrent_duplicate_job_storage():

    registry = JobRegistry()

    job = make_job()

    with ThreadPoolExecutor(
        max_workers=8,
    ) as executor:

        results = list(
            executor.map(
                registry.store,
                [job] * 30,
            )
        )

    assert results.count(True) == 1

    assert results.count(False) == 29

    assert registry.job_count == 1

    assert registry.total_bytes == (
        serialized_size(job)
    )


# =====================================================
# 13. REGISTRY CLEANUP
# =====================================================


def test_registry_clear_and_reuse():

    registry = JobRegistry()

    first = make_job()
    second = make_job()

    assert registry.store(first)
    assert registry.store(second)

    registry.clear()

    assert registry.job_count == 0
    assert registry.total_bytes == 0

    assert registry.get(first.job_id) is None

    assert registry.get(second.job_id) is None

    registry.clear()

    assert registry.store(first)

    assert registry.job_count == 1

    assert registry.total_bytes == (
        serialized_size(first)
    )


def test_oversized_duplicate_preserves_original_job():
    from backend.app.services.job_registry import JobStoreOutcome

    original = make_job("duplicate-test")

    registry = JobRegistry(
        max_job_bytes=serialized_size(original),
        max_total_bytes=serialized_size(original),
    )

    assert registry.store(original) is True

    duplicate = make_job(
        "duplicate-test",
        padding="x" * 5000,
    )

    assert (
        registry.store_with_outcome(duplicate)
        is JobStoreOutcome.DUPLICATE
    )

    assert registry.get(original.job_id) == original
    assert registry.job_count == 1

    oversized = make_job(
        "new-oversized-job",
        padding="x" * 5000,
    )

    assert (
        registry.store_with_outcome(oversized)
        is JobStoreOutcome.OVERSIZED
    )

    assert registry.get(original.job_id) == original
