from pathlib import Path
from typing import Dict, List, Optional

from changeflow.i18n.resources import translate
from changeflow.models import OperationalMetrics, WorkflowItem, WorkflowType
from changeflow.services.service_manager import ServiceContainer


class MainWindowLogic:
    """Presentation-agnostic UI Logic layer supporting filtering, i18n, and metrics."""

    def __init__(self, services: ServiceContainer, locale: str = "en") -> None:
        self._services = services
        self.locale = locale

    def set_locale(self, locale: str) -> None:
        self.locale = locale if locale in ("en", "ko") else "en"

    def get_filtered_workflows(
        self,
        product_group: Optional[str] = None,
        workflow_type: Optional[WorkflowType] = None,
    ) -> List[WorkflowItem]:
        items = self._services.workflow_repo.list_workflows()
        if product_group:
            items = [w for w in items if w.product_group == product_group]
        if workflow_type:
            items = [w for w in items if w.workflow_type == workflow_type]
        return items

    def get_dashboard_summary(
        self, product_group: Optional[str] = None
    ) -> Dict[str, object]:
        all_items = self._services.workflow_repo.list_workflows()
        filtered = self.get_filtered_workflows(product_group=product_group)
        global_metrics: OperationalMetrics = self._services.metrics_service.compute_metrics(all_items)
        selected_metrics: OperationalMetrics = self._services.metrics_service.compute_metrics(filtered)
        return {
            "title": translate("app_title", self.locale),
            "labels": {
                "backlog": translate("backlog", self.locale),
                "input": translate("input", self.locale),
                "output": translate("output", self.locale),
                "avg_cycle": translate("avg_cycle", self.locale),
            },
            "global": global_metrics,
            "selected": selected_metrics,
        }

    def export_filtered_report(
        self, output_path: Path, actor_username: str, product_group: Optional[str] = None
    ) -> Path:
        if not self._services.permission_service.has_permission(actor_username, "report.export"):
            raise PermissionError(f"User '{actor_username}' cannot export reports.")
        filtered = self.get_filtered_workflows(product_group=product_group)
        return self._services.metrics_service.export_audit_csv(filtered, output_path)
