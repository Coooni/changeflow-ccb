import csv
from pathlib import Path
from typing import Iterable, List, Optional

from changeflow.models import OperationalMetrics, WorkflowItem, WorkflowState


def _hours_between(wf: WorkflowItem, start: WorkflowState, end: WorkflowState) -> Optional[float]:
    t0 = wf.stage_timestamps.get(start)
    t1 = wf.stage_timestamps.get(end)
    if t0 is None or t1 is None:
        return None
    return round((t1 - t0).total_seconds() / 3600.0, 2)


class MetricsService:
    """Computes Backlog/Input/Output operational KPIs and exports stage-duration reports."""

    def compute_metrics(self, workflows: Iterable[WorkflowItem]) -> OperationalMetrics:
        items = list(workflows)
        output_items = [w for w in items if w.state == WorkflowState.COMPLETED]
        backlog_items = [w for w in items if w.state != WorkflowState.COMPLETED]

        cycle_times: List[float] = []
        for wf in output_items:
            hrs = _hours_between(wf, WorkflowState.DRAFT, WorkflowState.COMPLETED)
            if hrs is not None:
                cycle_times.append(hrs)

        avg_cycle = round(sum(cycle_times) / len(cycle_times), 2) if cycle_times else None
        return OperationalMetrics(
            total_workflows=len(items),
            backlog_count=len(backlog_items),
            input_count=len(items),
            output_count=len(output_items),
            avg_cycle_time_hours=avg_cycle,
        )

    def export_audit_csv(self, workflows: Iterable[WorkflowItem], output_path: Path) -> Path:
        fieldnames = [
            "ID",
            "Title",
            "WorkflowType",
            "ProductGroup",
            "Priority",
            "CurrentState",
            "CurrentOwner",
            "Duration_TechReview_Hrs",
            "Duration_PrimaryVerify_Hrs",
            "Duration_SecondaryVerify_Hrs",
            "Duration_Total_Hrs",
        ]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for wf in workflows:
                writer.writerow(
                    {
                        "ID": wf.workflow_id,
                        "Title": wf.title,
                        "WorkflowType": wf.workflow_type.value,
                        "ProductGroup": wf.product_group,
                        "Priority": wf.priority,
                        "CurrentState": wf.state.value,
                        "CurrentOwner": wf.current_owner or "",
                        "Duration_TechReview_Hrs": _hours_between(
                            wf, WorkflowState.DRAFT, WorkflowState.TECHNICAL_REVIEW
                        )
                        or "",
                        "Duration_PrimaryVerify_Hrs": _hours_between(
                            wf, WorkflowState.TECHNICAL_REVIEW, WorkflowState.PRIMARY_VERIFICATION
                        )
                        or "",
                        "Duration_SecondaryVerify_Hrs": _hours_between(
                            wf,
                            WorkflowState.PRIMARY_VERIFICATION,
                            WorkflowState.SECONDARY_VERIFICATION,
                        )
                        or "",
                        "Duration_Total_Hrs": _hours_between(
                            wf, WorkflowState.DRAFT, WorkflowState.COMPLETED
                        )
                        or "",
                    }
                )
        return output_path
