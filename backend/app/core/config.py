from typing import Literal, Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
