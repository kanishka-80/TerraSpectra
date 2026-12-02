"""Lightweight timing, memory and contextual logging for pipeline operations."""

import logging
import time
import tracemalloc

logger = logging.getLogger(__name__)


def profile_operation(
    operation,
    *,
    scene_id=None,
    tile_id=None,
    config_version="unconfirmed",
):
    """Run an operation and report elapsed time and traced peak memory.

    The operation result is returned unchanged inside the report.
    Existing tracemalloc sessions are not stopped by this function.
    """
    if not callable(operation):
        raise TypeError("operation must be callable")

    context = {
        "scene_id": scene_id or "unknown",
        "tile_id": tile_id or "unknown",
        "config_version": config_version or "unconfirmed",
    }

    tracing_was_active = tracemalloc.is_tracing()

    if not tracing_was_active:
        tracemalloc.start()

    before_current, before_peak = tracemalloc.get_traced_memory()
    started = time.perf_counter()

    try:
        result = operation()
    except Exception:
        elapsed = time.perf_counter() - started
        logger.exception(
            "pipeline_operation_failed scene_id=%s tile_id=%s "
            "config_version=%s elapsed_seconds=%.6f",
            context["scene_id"],
            context["tile_id"],
            context["config_version"],
            elapsed,
        )
        if not tracing_was_active:
            tracemalloc.stop()
        raise

    elapsed = time.perf_counter() - started
    current, peak = tracemalloc.get_traced_memory()

    if tracing_was_active:
        peak_memory = max(0, peak - before_peak)
    else:
        peak_memory = max(0, peak - before_current)

    report = {
        "result": result,
        "elapsed_seconds": elapsed,
        "peak_memory_bytes": int(peak_memory),
        **context,
    }

    logger.info(
        "pipeline_operation_complete scene_id=%s tile_id=%s "
        "config_version=%s elapsed_seconds=%.6f peak_memory_bytes=%d",
        report["scene_id"],
        report["tile_id"],
        report["config_version"],
        report["elapsed_seconds"],
        report["peak_memory_bytes"],
    )

    if not tracing_was_active:
        tracemalloc.stop()

    return report
