class InferenceError(Exception):
    """
    Base exception for controlled inference failures.
    """


class ModelUnavailableError(InferenceError):
    """
    Raised when the configured model cannot be used.
    """


class ModelExecutionError(InferenceError):
    """
    Raised when an expected model execution failure occurs.
    """


class DataProviderError(InferenceError):
    """
    Raised when the required model input provider
    cannot supply usable inference data.
    """


class PredictionOutputError(InferenceError):
    """
    Raised when prediction output validation fails.
    """


class ExecutionLimitError(InferenceError):
    """An execution resource limit has been exceeded."""


class TileLimitExceededError(ExecutionLimitError):
    """The requested or actual tile limit was exceeded."""


class PatchLimitExceededError(ExecutionLimitError):
    """The total patch budget was exceeded."""


class BatchLimitExceededError(ExecutionLimitError):
    """The maximum inference batch size was exceeded."""


class ExecutionTimeoutError(ExecutionLimitError):
    """The cooperative execution deadline was exceeded."""


class ExecutionCapacityError(ExecutionLimitError):
    """No execution capacity is currently available."""
