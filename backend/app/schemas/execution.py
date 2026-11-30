
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


PositiveInteger = Annotated[
    int,
    Field(strict=True, ge=1),
]

NonNegativeInteger = Annotated[
    int,
    Field(strict=True, ge=0),
]


class ExecutionLimitsSchema(BaseModel):
    """
    Explicit resource limits for a bounded execution.

    Values must be supplied by trusted backend configuration.
    No production capacity is assumed by this schema.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    max_tiles: PositiveInteger

    max_total_patches: PositiveInteger

    max_batch_size: PositiveInteger

    max_concurrent_executions: PositiveInteger

    timeout_seconds: float = Field(
        strict=True,
        gt=0,
        allow_inf_nan=False,
    )

    @model_validator(mode="after")
    def validate_batch_limit(self):
        if self.max_batch_size > self.max_total_patches:
            raise ValueError(
                "Batch limit cannot exceed total patch limit."
            )

        return self


class ExecutionWorkloadSchema(BaseModel):
    """
    Workload counts observed at an execution boundary.

    These counts must originate from the actual provider
    or execution workflow, not untrusted client claims.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    tile_count: NonNegativeInteger

    patch_count: NonNegativeInteger

    @model_validator(mode="after")
    def validate_workload_relationship(self):
        if self.tile_count == 0 and self.patch_count > 0:
            raise ValueError(
                "Patches cannot exist without source tiles."
            )

        return self


class ExecutionBatchSchema(BaseModel):
    """
    Describe one nonempty inference batch.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    batch_index: NonNegativeInteger

    patch_count: PositiveInteger
