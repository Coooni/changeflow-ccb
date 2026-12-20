from datetime import datetime, timedelta
from pathlib import Path

from changeflow.i18n.resources import translate
from changeflow.logic.main_window_logic import MainWindowLogic
from changeflow.models import WorkflowState
from changeflow.services.service_manager import ServiceManager
from changeflow.services.workflow_service import UnauthorizedTransitionError


def run_demo() -> None:
    services = ServiceManager.create_mock_stack(seed_data=True)
    logic = MainWindowLogic(services, locale="en")

    print("=== ChangeFlow CCB Clean-Room Demo ===")
    print(
        f"Cache refreshed {services.cache_service.refresh_count}x "
        f"(cached {len(services.cache_service.roles)} roles, "
        f"{len(services.cache_service.permissions)} permissions)\n"
    )

    t = datetime(2026, 1, 10, 14, 0, 0)

    # 1. Demonstrate RBAC blocking an unauthorized approval
    try:
        services.workflow_service.transition(
            workflow_id=1001,
            target_state=WorkflowState.PRIMARY_VERIFICATION,
            actor_username="eng_alex",
            next_owner="pe_casey",
            timestamp=t,
        )
    except UnauthorizedTransitionError as exc:
        print(f"[RBAC Guard] Blocked unauthorized transition: {exc}")

    # 2. Technical Writer returns workflow #1001 for rework, then Originator resubmits
    services.workflow_service.transition(
        workflow_id=1001,
        target_state=WorkflowState.RETURNED,
        actor_username="tw_morgan",
        next_owner="eng_alex",
        comment="Missing torque tolerance table in Section 3.",
        timestamp=t,
    )
    services.workflow_service.transition(
        workflow_id=1001,
        target_state=WorkflowState.TECHNICAL_REVIEW,
        actor_username="eng_alex",
        next_owner="tw_morgan",
        comment="Added tolerance table and updated diagram.",
        timestamp=t + timedelta(hours=3),
    )

    # 3. Complete multi-stage approval chain for #1001
    services.workflow_service.transition(
        1001, WorkflowState.PRIMARY_VERIFICATION, "tw_morgan", "pe_casey", "TW verified.", t + timedelta(hours=5)
    )
    services.workflow_service.transition(
        1001, WorkflowState.SECONDARY_VERIFICATION, "pe_casey", "qa_jordan", "Process verified.", t + timedelta(hours=11)
    )
    services.workflow_service.transition(
        1001, WorkflowState.NOTIFICATION, "qa_jordan", "tw_morgan", "QA sign-off complete.", t + timedelta(hours=15)
    )
    wf = services.workflow_service.transition(
        1001, WorkflowState.COMPLETED, "tw_morgan", None, "Published to floor.", t + timedelta(hours=16)
    )

    print(
        f"\n[Workflow #{wf.workflow_id}] Final State: "
        f"{translate(wf.state.value, 'en')} / {translate(wf.state.value, 'ko')}"
    )
    print(f"[Notifications Dispatched] {len(services.notification_repo.list_sent())} role-based events")

    # 4. Bilingual dashboard metrics
    for loc in ("en", "ko"):
        logic.set_locale(loc)
        summary = logic.get_dashboard_summary(product_group="Etch-Series-A")
        gm = summary["global"]
        print(f"\n--- Dashboard ({loc.upper()}): {summary['title']} ---")
        print(
            f"{summary['labels']['backlog']}: {gm.backlog_count} | "
            f"{summary['labels']['input']}: {gm.input_count} | "
            f"{summary['labels']['output']}: {gm.output_count} | "
            f"{summary['labels']['avg_cycle']}: {gm.avg_cycle_time_hours}"
        )

    # 5. Export audit CSV report
    report_path = logic.export_filtered_report(Path("audit_report.csv"), actor_username="tw_morgan")
    print(f"\n[Audit Report] Exported to {report_path.resolve()}")


if __name__ == "__main__":
    run_demo()
