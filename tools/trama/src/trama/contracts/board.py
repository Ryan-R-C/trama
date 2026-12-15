"""Board contract (Kanban board)."""

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Card(BaseModel):
    """Board card."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="Task ID, e.g., T-003-2")
    title: str = Field(..., description="Card title")
    column: str = Field(..., description="Current column")
    plan: str = Field(..., description="Plan path")
    rn: list[str] = Field(default_factory=list, description="Related business rules")
    branch: str = Field(default="", description="Git branch")
    pr: str | None = Field(default=None, description="PR link")
    updated_at: str = Field(..., description="ISO 8601 timestamp")


class Board(BaseModel):
    """Project Kanban board."""

    model_config = ConfigDict(populate_by_name=True)

    version: int = Field(default=1, description="Format version")
    columns: list[str] = Field(
        default=["Ideas", "Spec", "Plan", "Approved", "In Progress", "Review", "Done"],
        description="Column order",
    )
    cards: list[Card] = Field(default_factory=list, description="Active cards")

    @model_validator(mode="after")
    def validate_board(self) -> "Board":
        required_cols = {
            "Ideas",
            "Spec",
            "Plan",
            "Approved",
            "In Progress",
            "Review",
            "Done",
        }
        missing = required_cols - set(self.columns)
        if missing:
            raise ValueError(
                f"columns must contain at least: {', '.join(sorted(required_cols))}"
            )
        if not self.cards:
            raise ValueError("cards must contain at least one card")
        return self
