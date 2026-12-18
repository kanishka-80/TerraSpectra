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