from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class WorkflowState(str, Enum):
    DRAFT = "Draft"
    TECHNICAL_REVIEW = "TechnicalReview"
    PRIMARY_VERIFICATION = "PrimaryVerification"
    SECONDARY_VERIFICATION = "SecondaryVerification"
    RETURNED = "Returned"
    NOTIFICATION = "Notification"
    COMPLETED = "Completed"


class WorkflowType(str, Enum):
    CHANGE_MANAGEMENT = "ChangeManagement"
    REDLINE = "WorkInstructionRedline"
    DOCUMENT_CONTROL = "DocumentControl"
    REQUEST_TEMPLATE = "RequestTemplate"


@dataclass(frozen=True)
class Role:
    role_id: int
    name: str


@dataclass(frozen=True)
class Permission:
    permission_id: int
    key: str
    description: str


@dataclass(frozen=True)
class PermissionAssignment:
    role_id: int
    permission_id: int


@dataclass(frozen=True)
class User:
    username: str
    full_name: str
    role_id: int
    email: str


@dataclass(frozen=True)
class TransitionRecord:
    from_state: WorkflowState
    to_state: WorkflowState
    actor_username: str
    timestamp: datetime
    comment: str = ""


@dataclass(frozen=True)
class NotificationEvent:
    workflow_id: int
    recipients: List[str]
    subject: str
    body: str
    timestamp: datetime


@dataclass
class WorkflowItem:
    workflow_id: int
    title: str
    workflow_type: WorkflowType
    product_group: str
    priority: str
    originator: str
    current_owner: Optional[str]
    state: WorkflowState = WorkflowState.DRAFT
    created_at: datetime = field(default_factory=datetime.utcnow)
    stage_timestamps: Dict[WorkflowState, datetime] = field(default_factory=dict)
    history: List[TransitionRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.state not in self.stage_timestamps:
            self.stage_timestamps[self.state] = self.created_at


@dataclass(frozen=True)
class OperationalMetrics:
    total_workflows: int
    backlog_count: int
    input_count: int
    output_count: int
    avg_cycle_time_hours: Optional[float]
