import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from changeflow.logic.main_window_logic import MainWindowLogic
from changeflow.models import WorkflowState, WorkflowType
from changeflow.services.service_manager import ServiceManager
from changeflow.services.workflow_service import (
    InvalidTransitionError,
    UnauthorizedTransitionError,
)


class TestWorkflowEngine(unittest.TestCase):
    def test_happy_path_full_approval_and_notifications(self) -> None:
        services = ServiceManager.create_mock_stack(seed_data=True)
        t0 = datetime(2026, 1, 10, 12, 0, 0)

        services.workflow_service.transition(
            1003, WorkflowState.TECHNICAL_REVIEW, "eng_alex", "tw_morgan", "Initial submit", t0
        )
        services.workflow_service.transition(
            1003, WorkflowState.PRIMARY_VERIFICATION, "tw_morgan", "pe_casey", "TW ok", t0 + timedelta(hours=2)
        )
        services.workflow_service.transition(
            1003, WorkflowState.SECONDARY_VERIFICATION, "pe_casey", "qa_jordan", "PE ok", t0 + timedelta(hours=5)
        )
        services.workflow_service.transition(
            1003, WorkflowState.NOTIFICATION, "qa_jordan", "tw_morgan", "QA ok", t0 + timedelta(hours=8)
        )
        wf = services.workflow_service.transition(
            1003, WorkflowState.COMPLETED, "tw_morgan", None, "Published", t0 + timedelta(hours=10)
        )

        self.assertEqual(wf.state, WorkflowState.COMPLETED)
        self.assertEqual(len(wf.history), 5)
        self.assertEqual(len(services.notification_repo.list_sent()), 5)

    def test_rbac_blocks_unauthorized_role(self) -> None:
        services = ServiceManager.create_mock_stack(seed_data=True)
        with self.assertRaises(UnauthorizedTransitionError):
            services.workflow_service.transition(
                workflow_id=1001,
                target_state=WorkflowState.PRIMARY_VERIFICATION,
                actor_username="eng_alex",
                next_owner="pe_casey",
            )

    def test_invalid_state_skip_raises_error(self) -> None:
        services = ServiceManager.create_mock_stack(seed_data=True)
        with self.assertRaises(InvalidTransitionError):
            services.workflow_service.transition(
                workflow_id=1003,
                target_state=WorkflowState.COMPLETED,
                actor_username="admin_sam",
            )

    def test_mandatory_owner_gate_prevents_stalled_workflow(self) -> None:
        services = ServiceManager.create_mock_stack(seed_data=True)
        wf = services.workflow_repo.get_workflow(1003)
        assert wf is not None
        wf.current_owner = None
        services.workflow_repo.save_workflow(wf)

        with self.assertRaisesRegex(InvalidTransitionError, "mandatory"):
            services.workflow_service.transition(
                workflow_id=1003,
                target_state=WorkflowState.TECHNICAL_REVIEW,
                actor_username="eng_alex",
                next_owner="",
            )

    def test_return_rework_loop_and_resubmission(self) -> None:
        services = ServiceManager.create_mock_stack(seed_data=True)
        wf = services.workflow_service.transition(
            1001, WorkflowState.RETURNED, "tw_morgan", "eng_alex", "Clarify step 4"
        )
        self.assertEqual(wf.state, WorkflowState.RETURNED)
        self.assertEqual(wf.current_owner, "eng_alex")

        wf = services.workflow_service.transition(
            1001, WorkflowState.TECHNICAL_REVIEW, "eng_alex", "tw_morgan", "Clarified step 4"
        )
        self.assertEqual(wf.state, WorkflowState.TECHNICAL_REVIEW)

    def test_cache_service_and_metrics_and_csv_export(self) -> None:
        services = ServiceManager.create_mock_stack(seed_data=True)
        logic = MainWindowLogic(services, locale="ko")

        summary = logic.get_dashboard_summary(product_group="Etch-Series-A")
        self.assertEqual(summary["global"].total_workflows, 3)
        self.assertEqual(summary["global"].output_count, 1)
        self.assertEqual(summary["global"].backlog_count, 2)
        self.assertEqual(summary["global"].avg_cycle_time_hours, 34.0)
        self.assertEqual(summary["selected"].total_workflows, 2)
        self.assertIn("작업지시서", str(summary["title"]))

        filtered = logic.get_filtered_workflows(workflow_type=WorkflowType.REDLINE)
        self.assertEqual(len(filtered), 1)

        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = logic.export_filtered_report(Path(tmpdir) / "audit.csv", actor_username="tw_morgan")
            self.assertTrue(csv_path.exists())
            content = csv_path.read_text(encoding="utf-8")
            self.assertIn("Duration_Total_Hrs", content)
            self.assertIn("1002", content)


if __name__ == "__main__":
    unittest.main()
