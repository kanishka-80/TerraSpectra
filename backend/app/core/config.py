
from typing import Literal, Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)


class Settings(BaseSettings):
    APP_NAME: str = "TerraSpectra API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # Inference Mode Configuration
    INFERENCE_MODE: Literal["mock", "model"] = "mock"

    # ML Model Configuration
    MODEL_ARTIFACT_PATH: Optional[str] = None
    MODEL_DEVICE: str = "cpu"

    # Geospatial Request Configuration
    DEFAULT_MAX_TILES: int = Field(default=50, ge=1)
    MAX_ALLOWED_TILES: int = Field(default=50, ge=1)

    # Bounded Execution Configuration
    # Production limits must be explicitly configured.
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

    # Logging Configuration
    LOG_LEVEL: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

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

    def get_execution_limits(
        self,
    ) -> ExecutionLimitsSchema | None:
        """
        Return validated execution limits when configured.

        An absent configuration does not enable bounded
        model execution or imply production readiness.
        """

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
    )


settings = Settings()
