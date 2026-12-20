from datetime import datetime, timedelta
from typing import Dict, List, Optional

from changeflow.models import (
    NotificationEvent,
    Permission,
    PermissionAssignment,
    Role,
    User,
    WorkflowItem,
    WorkflowState,
    WorkflowType,
)
from changeflow.repositories.interfaces import (
    INotificationRepository,
    IPermissionRepository,
    IWorkflowRepository,
)


class MockWorkflowRepository(IWorkflowRepository):
    def __init__(self, seed_data: bool = True) -> None:
        self._store: Dict[int, WorkflowItem] = {}
        if seed_data:
            self._load_synthetic_seed()

    def _load_synthetic_seed(self) -> None:
        base = datetime(2026, 1, 10, 9, 0, 0)
        wf1 = WorkflowItem(
            workflow_id=1001,
            title="Update Chamber Calibration Torque Spec (Rev C)",
            workflow_type=WorkflowType.CHANGE_MANAGEMENT,
            product_group="Etch-Series-A",
            priority="High",
            originator="eng_alex",
            current_owner="tw_morgan",
            state=WorkflowState.TECHNICAL_REVIEW,
            created_at=base,
            stage_timestamps={
                WorkflowState.DRAFT: base,
                WorkflowState.TECHNICAL_REVIEW: base + timedelta(hours=2),
            },
        )
        wf2 = WorkflowItem(
            workflow_id=1002,
            title="Redline Safety Interlock Verification Checklist",
            workflow_type=WorkflowType.REDLINE,
            product_group="Deposition-Series-B",
            priority="Critical",
            originator="eng_alex",
            current_owner="qa_jordan",
            state=WorkflowState.COMPLETED,
            created_at=base - timedelta(days=2),
            stage_timestamps={
                WorkflowState.DRAFT: base - timedelta(days=2),
                WorkflowState.TECHNICAL_REVIEW: base - timedelta(days=2) + timedelta(hours=3),
                WorkflowState.PRIMARY_VERIFICATION: base - timedelta(days=2) + timedelta(hours=9),
                WorkflowState.SECONDARY_VERIFICATION: base - timedelta(days=1) + timedelta(hours=2),
                WorkflowState.NOTIFICATION: base - timedelta(days=1) + timedelta(hours=6),
                WorkflowState.COMPLETED: base - timedelta(days=1) + timedelta(hours=10),
            },
        )
        wf3 = WorkflowItem(
            workflow_id=1003,
            title="Standardize Vacuum Pump Maintenance Template",
            workflow_type=WorkflowType.DOCUMENT_CONTROL,
            product_group="Etch-Series-A",
            priority="Medium",
            originator="eng_alex",
            current_owner="tw_morgan",
            state=WorkflowState.DRAFT,
            created_at=base + timedelta(hours=4),
        )
        for wf in (wf1, wf2, wf3):
            self._store[wf.workflow_id] = wf

    def is_mocked(self) -> bool:
        return True

    def list_workflows(self) -> List[WorkflowItem]:
        return list(self._store.values())

    def get_workflow(self, workflow_id: int) -> Optional[WorkflowItem]:
        return self._store.get(workflow_id)

    def save_workflow(self, workflow: WorkflowItem) -> WorkflowItem:
        self._store[workflow.workflow_id] = workflow
        return workflow


class MockPermissionRepository(IPermissionRepository):
    def __init__(self) -> None:
        self._roles = [
            Role(1, "Originator"),
            Role(2, "TechnicalWriter"),
            Role(3, "ProcessEngineer"),
            Role(4, "QualityAssurance"),
            Role(5, "Admin"),
        ]
        self._permissions = [
            Permission(10, "workflow.submit", "Submit draft or resubmit returned workflow"),
            Permission(20, "workflow.tech_review", "Approve technical documentation review"),
            Permission(30, "workflow.primary_verify", "Complete primary engineering verification"),
            Permission(40, "workflow.secondary_verify", "Complete secondary QA verification"),
            Permission(50, "workflow.return", "Return workflow for rework"),
            Permission(60, "workflow.complete", "Publish and complete workflow"),
            Permission(70, "report.export", "Export audit metrics report"),
        ]
        self._assignments = [
            PermissionAssignment(1, 10),
            PermissionAssignment(1, 70),
            PermissionAssignment(2, 20),
            PermissionAssignment(2, 50),
            PermissionAssignment(2, 60),
            PermissionAssignment(2, 70),
            PermissionAssignment(3, 30),
            PermissionAssignment(3, 50),
            PermissionAssignment(3, 70),
            PermissionAssignment(4, 40),
            PermissionAssignment(4, 50),
            PermissionAssignment(4, 60),
            PermissionAssignment(4, 70),
            *[PermissionAssignment(5, p.permission_id) for p in self._permissions],
        ]
        self._users = [
            User("eng_alex", "Alex Rivera", 1, "alex.rivera@example.com"),
            User("tw_morgan", "Morgan Lee", 2, "morgan.lee@example.com"),
            User("pe_casey", "Casey Park", 3, "casey.park@example.com"),
            User("qa_jordan", "Jordan Kim", 4, "jordan.kim@example.com"),
            User("admin_sam", "Sam Taylor", 5, "sam.taylor@example.com"),
        ]

    def is_mocked(self) -> bool:
        return True

    def get_roles(self) -> List[Role]:
        return list(self._roles)

    def get_permissions(self) -> List[Permission]:
        return list(self._permissions)

    def get_permission_assignments(self) -> List[PermissionAssignment]:
        return list(self._assignments)

    def get_users(self) -> List[User]:
        return list(self._users)


class MockNotificationRepository(INotificationRepository):
    def __init__(self) -> None:
        self._sent: List[NotificationEvent] = []

    def is_mocked(self) -> bool:
        return True

    def send(self, event: NotificationEvent) -> None:
        self._sent.append(event)

    def list_sent(self) -> List[NotificationEvent]:
        return list(self._sent)
