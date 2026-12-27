from datetime import datetime, timezone
from enum import Enum

from sqlmodel import Field, SQLModel


class Severity(str, Enum):
    low = "low"
    high = "high"
    critical = "critical"


class Status(str, Enum):
    open = "open"
    resolved = "resolved"


class IncidentCreate(SQLModel):
    title: str = Field(min_length=3, max_length=100)
    severity: Severity


class Incident(IncidentCreate, table=True):
    id: int | None = Field(default=None, primary_key=True)
    status: Status = Status.open
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))