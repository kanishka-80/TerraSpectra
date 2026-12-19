from contextlib import contextmanager
from hashlib import sha256
from threading import Lock
import json

from fastapi import HTTPException

from backend.app.services.inference_exceptions import (
    ExecutionCapacityError,
)


class AnalysisAdmissionController:
    """Bound active analyses within one application process."""

    def __init__(self, max_active: int):
        if type(max_active) is not int or max_active < 1:
            raise ValueError("Invalid analysis capacity.")

        self._max_active = max_active
        self._active = set()
        self._lock = Lock()

    @property
    def active_count(self):
        with self._lock:
            return len(self._active)

    @contextmanager
    def acquire(self, request):
        canonical = json.dumps(
            request.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )

        fingerprint = sha256(
            canonical.encode("utf-8")
        ).digest()

        with self._lock:
            if fingerprint in self._active:
                raise HTTPException(
                    status_code=409,
                    detail="Identical analysis already running.",
                )

            if len(self._active) >= self._max_active:
                raise ExecutionCapacityError(
                    "Analysis capacity unavailable."
                )

            self._active.add(fingerprint)

        try:
            yield
        finally:
            with self._lock:
                self._active.remove(fingerprint)


def ensure_response_size(response, max_bytes):
    """Reject oversized serialized analysis responses."""

    payload_size = len(
        response.model_dump_json(
            by_alias=True,
        ).encode("utf-8")
    )

    if payload_size > max_bytes:
        raise HTTPException(
            status_code=500,
            detail="Analysis response exceeds size limit.",
        )
