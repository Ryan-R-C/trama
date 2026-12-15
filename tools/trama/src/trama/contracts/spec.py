"""Spec contract (docs/spec/ collection)."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BusinessRule(BaseModel):
    """A numbered business rule."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="RN-XXX")
    rule: str = Field(..., description="Rule description")
    example: str = Field(..., description="Concrete example")
    expected_test: str = Field(..., description="Expected test name")
    source: str = Field(..., description="Source: interview | file:line")

    @field_validator("id")
    @classmethod
    def validate_rn_id(cls, v: str) -> str:
        import re

        if not re.match(r"^RN-\d{1,3}$", v):
            raise ValueError("id must follow pattern RN-XXX (e.g., RN-001)")
        return v


class Spec(BaseModel):
    """Complete project/feature specification."""

    model_config = ConfigDict(populate_by_name=True)

    version: int = Field(default=1, description="Format version")
    briefing: str = Field(..., description="Original request")
    objectives: list[str] = Field(..., description="Objectives in priority order")
    audience: str = Field(default="", description="Target audience")
    deadline: str = Field(default="", description="Estimated deadline")
    assumptions: list[str] = Field(default_factory=list, description="Assumptions")
    rules: list[BusinessRule] = Field(
        default_factory=list, description="Business rules"
    )
    out_of_scope: list[str] = Field(default_factory=list, description="Out of scope")

    @field_validator("briefing")
    @classmethod
    def validate_briefing(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("briefing is required")
        return v

    @field_validator("objectives")
    @classmethod
    def validate_objectives(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("objectives must contain at least one item")
        return v
