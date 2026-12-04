from typing import Literal, Optional
from urllib.parse import urlsplit

from pydantic import (
    Field,
    field_validator,
    model_validator,
)

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)


class Settings(BaseSettings):

    APP_NAME: str = "TerraSpectra API"
    APP_VERSION: str = "1.0.0"
    APP_ENV: Literal[
        "development",
        "test",
        "production",
    ] = "development"

    DEBUG: bool = False
    API_PREFIX: str = Field(
        default="/api/v1",
        pattern=r"^/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*$",
    )

    # Inference configuration

    INFERENCE_MODE: Literal[
        "mock",
        "model",
    ] = "mock"

    MODEL_ARTIFACT_PATH: Optional[str] = None
    MODEL_DEVICE: str = "cpu"

    # Geospatial configuration

    DEFAULT_MAX_TILES: int = Field(
        default=50,
        ge=1,
    )

    MAX_ALLOWED_TILES: int = Field(
        default=50,
        ge=1,
    )

    # Bounded execution configuration

    MAX_TOTAL_PATCHES: Optional[int] = Field(
        default=None,
        ge=1,
    )

    MAX_BATCH_SIZE: Optional[int] = Field(
        default=None,
        ge=1,
    )

    MAX_CONCURRENT_EXECUTIONS: Optional[int] = Field(
        default=None,
        ge=1,
    )

    EXECUTION_TIMEOUT_SECONDS: Optional[float] = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
    )

    # HTTP analysis resource limits

    MAX_ANALYSIS_REQUEST_BYTES: int = Field(
        default=64 * 1024,
        ge=1024,
        le=16 * 1024 * 1024,
    )

    MAX_ANALYSIS_RESPONSE_BYTES: int = Field(
        default=4 * 1024 * 1024,
        ge=1024,
        le=64 * 1024 * 1024,
    )

    MAX_ACTIVE_ANALYSES: int = Field(
        default=4,
        ge=1,
        le=64,
    )

    # Frontend integration configuration
    # Origins must be explicitly authorized.

    CORS_ALLOWED_ORIGINS: list[str] = Field(
        default_factory=list
    )

    # Logging configuration

    LOG_LEVEL: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    @field_validator("CORS_ALLOWED_ORIGINS")
    @classmethod
    def validate_cors_origins(cls, origins):

        validated = []

        for origin in origins:

            if (
                not origin
                or "*" in origin
                or any(
                    char.isspace()
                    for char in origin
                )
            ):
                raise ValueError(
                    "CORS origins must be explicit HTTP origins."
                )

            try:
                parsed = urlsplit(origin)
                _ = parsed.port
            except ValueError:
                raise ValueError(
                    "Invalid CORS origin."
                ) from None

            if (
                parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
                or "?" in origin
                or "#" in origin
            ):
                raise ValueError(
                    "Invalid CORS origin."
                )

            if origin not in validated:
                validated.append(origin)

        return validated

    @model_validator(mode="after")
    def validate_tile_limits(self):

        if self.DEFAULT_MAX_TILES > self.MAX_ALLOWED_TILES:
            raise ValueError(
                "DEFAULT_MAX_TILES cannot exceed MAX_ALLOWED_TILES"
            )

        return self

    @model_validator(mode="after")
    def validate_execution_configuration(self):

        values = (
            self.MAX_TOTAL_PATCHES,
            self.MAX_BATCH_SIZE,
            self.MAX_CONCURRENT_EXECUTIONS,
            self.EXECUTION_TIMEOUT_SECONDS,
        )

        configured = [
            value is not None
            for value in values
        ]

        if any(configured) and not all(configured):
            raise ValueError(
                "Execution limits must be configured together."
            )

        if all(configured):
            self.get_execution_limits()

        return self

    @model_validator(mode="after")
    def validate_deployment_configuration(self):

        if self.APP_ENV == "production":

            if self.DEBUG:
                raise ValueError(
                    "Debug mode is prohibited in production."
                )

            if any(
                urlsplit(origin).scheme != "https"
                for origin in self.CORS_ALLOWED_ORIGINS
            ):
                raise ValueError(
                    "Production CORS requires HTTPS origins."
                )

        return self

    def get_execution_limits(
        self,
    ) -> ExecutionLimitsSchema | None:

        values = (
            self.MAX_TOTAL_PATCHES,
            self.MAX_BATCH_SIZE,
            self.MAX_CONCURRENT_EXECUTIONS,
            self.EXECUTION_TIMEOUT_SECONDS,
        )

        if all(value is None for value in values):
            return None

        if any(value is None for value in values):
            raise ValueError(
                "Execution limits are incompletely configured."
            )

        return ExecutionLimitsSchema(
            max_tiles=self.MAX_ALLOWED_TILES,
            max_total_patches=self.MAX_TOTAL_PATCHES,
            max_batch_size=self.MAX_BATCH_SIZE,
            max_concurrent_executions=(
                self.MAX_CONCURRENT_EXECUTIONS
            ),
            timeout_seconds=(
                self.EXECUTION_TIMEOUT_SECONDS
            ),
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )


settings = Settings()
