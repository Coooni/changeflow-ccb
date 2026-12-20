from dataclasses import dataclass

from changeflow.repositories.mock_repositories import (
    MockNotificationRepository,
    MockPermissionRepository,
    MockWorkflowRepository,
)
from changeflow.services.cache_service import CacheService
from changeflow.services.metrics_service import MetricsService
from changeflow.services.permission_service import PermissionService
from changeflow.services.workflow_service import WorkflowService


@dataclass
class ServiceContainer:
    workflow_repo: MockWorkflowRepository
    permission_repo: MockPermissionRepository
    notification_repo: MockNotificationRepository
    cache_service: CacheService
    permission_service: PermissionService
    workflow_service: WorkflowService
    metrics_service: MetricsService


class ServiceManager:
    """Factory wiring repositories and services (mirrors the production DI boundary)."""

    @staticmethod
    def create_mock_stack(seed_data: bool = True) -> ServiceContainer:
        workflow_repo = MockWorkflowRepository(seed_data=seed_data)
        permission_repo = MockPermissionRepository()
        notification_repo = MockNotificationRepository()
        cache_service = CacheService(permission_repo)
        permission_service = PermissionService(cache_service)
        workflow_service = WorkflowService(
            workflow_repo=workflow_repo,
            permission_service=permission_service,
            notification_repo=notification_repo,
        )
        metrics_service = MetricsService()
        return ServiceContainer(
            workflow_repo=workflow_repo,
            permission_repo=permission_repo,
            notification_repo=notification_repo,
            cache_service=cache_service,
            permission_service=permission_service,
            workflow_service=workflow_service,
            metrics_service=metrics_service,
        )
