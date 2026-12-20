from abc import ABC, abstractmethod
from typing import List, Optional

from changeflow.models import (
    NotificationEvent,
    Permission,
    PermissionAssignment,
    Role,
    User,
    WorkflowItem,
)


class IWorkflowRepository(ABC):
    @abstractmethod
    def is_mocked(self) -> bool:
        ...

    @abstractmethod
    def list_workflows(self) -> List[WorkflowItem]:
        ...

    @abstractmethod
    def get_workflow(self, workflow_id: int) -> Optional[WorkflowItem]:
        ...

    @abstractmethod
    def save_workflow(self, workflow: WorkflowItem) -> WorkflowItem:
        ...


class IPermissionRepository(ABC):
    @abstractmethod
    def is_mocked(self) -> bool:
        ...

    @abstractmethod
    def get_roles(self) -> List[Role]:
        ...

    @abstractmethod
    def get_permissions(self) -> List[Permission]:
        ...

    @abstractmethod
    def get_permission_assignments(self) -> List[PermissionAssignment]:
        ...

    @abstractmethod
    def get_users(self) -> List[User]:
        ...


class INotificationRepository(ABC):
    @abstractmethod
    def is_mocked(self) -> bool:
        ...

    @abstractmethod
    def send(self, event: NotificationEvent) -> None:
        ...

    @abstractmethod
    def list_sent(self) -> List[NotificationEvent]:
        ...
