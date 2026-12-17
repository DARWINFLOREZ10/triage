from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.data.models import (
    DocumentStatus,
    InvestigationStatus,
    MessageRole,
    Role,
    Severity,
)

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
    role: Literal[Role.ADMIN, Role.OPERATOR] = Role.OPERATOR


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: Role


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    size_bytes: int
    status: DocumentStatus
    error: str | None
    created_at: datetime


class DocumentDetail(DocumentOut):
    chunk_count: int


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=3, max_length=1000)
    conversation_id: UUID | None = None


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: MessageRole
    content: str
    sources: list[dict]
    created_at: datetime


class AlertIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    source: str = Field(min_length=1, max_length=80)
    external_id: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=4000)
    severity: Severity
    service: str = Field(min_length=1, max_length=80, pattern=r"^[a-z0-9][a-z0-9-]*$")


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: str
    external_id: str
    title: str
    description: str
    severity: Severity
    service: str
    created_at: datetime


class InvestigationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    alert_id: UUID
    status: InvestigationStatus
    action: str | None
    target: str | None
    reason: str | None
    sources: list[dict]
    steps: list[dict]
    error: str | None
    created_at: datetime
    proposed_at: datetime | None
    decided_by: UUID | None
    decided_at: datetime | None
    decision_note: str | None
    executed_at: datetime | None
    execution_result: str | None


class Decision(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    note: str = Field(default="", max_length=500)
