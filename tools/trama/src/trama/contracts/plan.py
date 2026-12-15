"""Plan contract (docs/plans/NNN-slug.md frontmatter)."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Task(BaseModel):
    """Individual task in a plan."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="Task ID, e.g., T-003-1")
    title: str = Field(..., description="Task title")
    layer: str = Field(
        ..., description="Layer: model | repository | service | controller | view"
    )
    files: list[str] = Field(..., description="List of allowed files (accepts glob)")
    acceptance: list[str] = Field(
        default_factory=list, description="Acceptance criteria"
    )
    tests: list[str] = Field(default_factory=list, description="Names of RN tests")

    @field_validator("layer")
    @classmethod
    def validate_layer(cls, v: str) -> str:
        allowed = {"model", "repository", "service", "controller", "view"}
        if v not in allowed:
            raise ValueError(f"layer must be one of: {', '.join(sorted(allowed))}")
        return v


class Plan(BaseModel):
    """Plan of tasks generated from an approved spec."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="Plan ID")
    title: str = Field(..., description="Plan title")
    spec_sha256: str = Field(..., description="SHA-256 of approved spec")
    rn: list[str] = Field(
        default_factory=list, description="Business rules implemented"
    )
    tasks: list[Task] = Field(..., description="Plan tasks")
    risks: list[str] = Field(default_factory=list, description="Identified risks")
