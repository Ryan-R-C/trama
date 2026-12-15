#!/usr/bin/env python3
"""Approval contract (RN-503).

Human approval for spec, plan, or PR documents.
"""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskScope(BaseModel):
    """Scope of files recorded in plan approval (consumed by hook T-14)."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="Task ID from plan (T-NNN-N)")
    files: list[str] = Field(..., description="Allowed file patterns for the task")


class Approval(BaseModel):
    """Human approval for spec, plan, or PR."""

    model_config = ConfigDict(populate_by_name=True)

    version: int = Field(..., description="Approval version")
    type: str = Field("plan", description="spec | plan | pr")
    document: str = Field(..., description="Document path")
    sha256: str = Field(
        ..., description="Normalized SHA-256 hash (LF, no trailing spaces)"
    )
    approved_by: str = Field(..., description="Approver name and email")
    at: str = Field(..., description="ISO 8601 timestamp")
    origin: str = Field(..., description="local | github-label | runner")
    notes: str = Field(default="", description="Notes")
    task: str = Field(
        default="",
        description="Approved task (T-NNN-N); empty = entire document",
    )
    scope_tasks: list[TaskScope] = Field(
        default_factory=list,
        description="Task scope recorded in plan approval (T-14)",
    )

    @field_validator("sha256")
    @classmethod
    def validate_sha256(cls, v: str) -> str:
        if len(v) != 64:
            raise ValueError("sha256 must be exactly 64 hexadecimal characters")
        try:
            bytes.fromhex(v)
        except ValueError:
            raise ValueError("sha256 must be valid hexadecimal")
        return v

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        allowed = {"spec", "plan", "pr"}
        if v not in allowed:
            raise ValueError(f"type must be one of: {', '.join(sorted(allowed))}")
        return v
