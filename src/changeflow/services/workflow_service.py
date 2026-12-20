from datetime import datetime
from typing import Dict, Optional, Set, Tuple

from changeflow.models import (
    NotificationEvent,
    TransitionRecord,
    WorkflowItem,
    WorkflowState,
)
from changeflow.repositories.interfaces import (
    INotificationRepository,
    IWorkflowRepository,
)
from changeflow.services.permission_service import PermissionService


class WorkflowError(Exception):
    """Base domain error for invalid workflow operations."""


class UnauthorizedTransitionError(WorkflowError):
    """Raised when the actor lacks RBAC permission for the requested transition."""


class InvalidTransitionError(WorkflowError):
    """Raised when the state transition edge or owner gate is invalid."""


ALLOWED_TRANSITIONS: Dict[WorkflowState, Set[WorkflowState]] = {
    WorkflowState.DRAFT: {WorkflowState.TECHNICAL_REVIEW},
    WorkflowState.TECHNICAL_REVIEW: {
        WorkflowState.PRIMARY_VERIFICATION,
        WorkflowState.RETURNED,
    },
    WorkflowState.PRIMARY_VERIFICATION: {
        WorkflowState.SECONDARY_VERIFICATION,
        WorkflowState.RETURNED,
    },
    WorkflowState.SECONDARY_VERIFICATION: {
        WorkflowState.NOTIFICATION,
        WorkflowState.RETURNED,
    },
    WorkflowState.RETURNED: {WorkflowState.TECHNICAL_REVIEW},
    WorkflowState.NOTIFICATION: {WorkflowState.COMPLETED},
    WorkflowState.COMPLETED: set(),
}

REQUIRED_PERMISSION: Dict[Tuple[WorkflowState, WorkflowState], str] = {
    (WorkflowState.DRAFT, WorkflowState.TECHNICAL_REVIEW): "workflow.submit",
    (WorkflowState.RETURNED, WorkflowState.TECHNICAL_REVIEW): "workflow.submit",
    (WorkflowState.TECHNICAL_REVIEW, WorkflowState.PRIMARY_VERIFICATION): "workflow.tech_review",
    (WorkflowState.PRIMARY_VERIFICATION, WorkflowState.SECONDARY_VERIFICATION): "workflow.primary_verify",
    (WorkflowState.SECONDARY_VERIFICATION, WorkflowState.NOTIFICATION): "workflow.secondary_verify",
    (WorkflowState.NOTIFICATION, WorkflowState.COMPLETED): "workflow.complete",
}


class WorkflowService:
    """State-transition engine enforcing RBAC, mandatory owner gates, and role notifications."""

    def __init__(
        self,
        workflow_repo: IWorkflowRepository,
        permission_service: PermissionService,
        notification_repo: INotificationRepository,
    ) -> None:
        self._workflow_repo = workflow_repo
        self._permission_service = permission_service
        self._notification_repo = notification_repo

    def transition(
        self,
        workflow_id: int,
        target_state: WorkflowState,
        actor_username: str,
        next_owner: Optional[str] = None,
        comment: str = "",
        timestamp: Optional[datetime] = None,
    ) -> WorkflowItem:
        wf = self._workflow_repo.get_workflow(workflow_id)
        if wf is None:
            raise InvalidTransitionError(f"Workflow {workflow_id} not found.")

        allowed = ALLOWED_TRANSITIONS.get(wf.state, set())
        if target_state not in allowed:
            raise InvalidTransitionError(
                f"Transition {wf.state.value} -> {target_state.value} is not permitted."
            )

        required_perm = (
            "workflow.return"
            if target_state == WorkflowState.RETURNED
            else REQUIRED_PERMISSION[(wf.state, target_state)]
        )
        if not self._permission_service.has_permission(actor_username, required_perm):
            raise UnauthorizedTransitionError(
                f"User '{actor_username}' lacks permission '{required_perm}'."
            )

        resolved_owner = next_owner if next_owner is not None else wf.current_owner
        if target_state != WorkflowState.COMPLETED and not resolved_owner:
            raise InvalidTransitionError(
                f"A next owner is mandatory when transitioning to {target_state.value}."
            )

        now = timestamp or datetime.utcnow()
        previous_state = wf.state
        wf.state = target_state
        wf.current_owner = resolved_owner
        wf.stage_timestamps[target_state] = now
        wf.history.append(
            TransitionRecord(
                from_state=previous_state,
                to_state=target_state,
                actor_username=actor_username,
                timestamp=now,
                comment=comment,
            )
        )
        self._workflow_repo.save_workflow(wf)
        self._dispatch_notification(wf, previous_state, actor_username, comment, now)
        return wf

    def _dispatch_notification(
        self,
        wf: WorkflowItem,
        previous_state: WorkflowState,
        actor_username: str,
        comment: str,
        timestamp: datetime,
    ) -> None:
        recipients = set()
        for uname in (wf.originator, wf.current_owner):
            if uname:
                user = self._permission_service.get_user(uname)
                if user:
                    recipients.add(user.email)
        if not recipients:
            return
        self._notification_repo.send(
            NotificationEvent(
                workflow_id=wf.workflow_id,
                recipients=sorted(recipients),
                subject=f"[ChangeFlow #{wf.workflow_id}] {previous_state.value} -> {wf.state.value}",
                body=f"Updated by {actor_username}. Comment: {comment or 'N/A'}",
                timestamp=timestamp,
            )
        )
