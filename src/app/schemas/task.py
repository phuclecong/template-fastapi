"""Task request/response schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    model_validator,
)

from app.core.time import ensure_utc
from app.models.task import Priority, Status
from app.schemas.common import reject_null_for_non_nullable_fields


class Task(BaseModel):
    """The public representation of a task."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str | None = None
    status: Status
    priority: Priority | None = None
    assignee_id: str | None = Field(default=None, serialization_alias="assigneeId")
    due_date: datetime | None = Field(default=None, serialization_alias="dueDate")
    created_at: datetime = Field(serialization_alias="createdAt")
    updated_at: datetime = Field(serialization_alias="updatedAt")
    created_by: str | None = Field(serialization_alias="createdBy")
    updated_by: str | None = Field(serialization_alias="updatedBy")

    @field_serializer("created_at", "updated_at", "due_date")
    def _serialize_datetimes(self, value: datetime | None) -> datetime | None:
        # SQLite reads DateTime back naive; normalize so every endpoint emits UTC.
        return ensure_utc(value) if value is not None else None


class TaskCreateRequest(BaseModel):
    """Body of POST /tasks."""

    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    status: Status = Status.TODO
    priority: Priority | None = None
    assignee_id: str | None = Field(default=None, validation_alias="assigneeId")
    due_date: AwareDatetime | None = Field(default=None, validation_alias="dueDate")


class TaskUpdateRequest(BaseModel):
    """Body of PATCH /tasks/{id}; omitted fields are unchanged, explicit null clears."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    status: Status | None = None
    priority: Priority | None = None
    assignee_id: str | None = Field(default=None, validation_alias="assigneeId")
    due_date: AwareDatetime | None = Field(default=None, validation_alias="dueDate")

    @model_validator(mode="after")
    def _reject_null_for_non_nullable_fields(self) -> TaskUpdateRequest:
        """``title`` and ``status`` are not nullable per the contract, unlike the
        clearable fields (description, priority, assigneeId, dueDate)."""
        reject_null_for_non_nullable_fields(self, "title", "status")
        return self


class BulkFailure(BaseModel):
    """A single id that was not updated, and the reason."""

    id: str
    reason: str


class TaskBulkUpdateRequest(BaseModel):
    """Body of PATCH /tasks/bulk; requires one of status, priority, assigneeId, or dueDate."""

    ids: list[str] = Field(min_length=1)
    status: Status | None = None
    priority: Priority | None = None
    assignee_id: str | None = Field(default=None, validation_alias="assigneeId")
    due_date: AwareDatetime | None = Field(default=None, validation_alias="dueDate")

    @model_validator(mode="after")
    def _reject_null_status(self) -> TaskBulkUpdateRequest:
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")
        return self

    @model_validator(mode="after")
    def _require_update_field(self) -> TaskBulkUpdateRequest:
        if not self.model_fields_set.intersection(
            {"status", "priority", "assignee_id", "due_date"}
        ):
            raise ValueError(
                "At least one of status, priority, assigneeId, or dueDate is required."
            )
        return self


class TaskBulkUpdateResponse(BaseModel):
    """Result of a bulk update: how many tasks updated, plus per-id failures."""

    updated: int
    failed: list[BulkFailure]
