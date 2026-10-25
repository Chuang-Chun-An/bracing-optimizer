"""Read-only projection of existing reports, retaining operation applicability."""
from __future__ import annotations

from dataclasses import dataclass

from .input_issue_locations import InputIssueLocation
from .project_validation import ValidationIssue
from .project_checks import ProjectCheckReport
from .project_solver_readiness import CalculationOperation


@dataclass(frozen=True)
class InputProblem:
    issue: ValidationIssue
    source: str
    locations: tuple[InputIssueLocation, ...]
    scope_label: str = ""
    operations: tuple[CalculationOperation, ...] = ()
    member_ids: tuple[str, ...] = ()
    zoning: str | None = None


def issue_locations(issue: ValidationIssue) -> tuple[InputIssueLocation, ...]:
    if issue.locations:
        return tuple(location.resolve(issue.table, issue.row_index) for location in issue.locations)
    # An old explicit field is reliable; missing field/slot remains a row fallback.
    fields = ("FromWaler", "ToWaler") if issue.field == "FromWaler/ToWaler" else (issue.field or "",)
    return tuple(InputIssueLocation(name, issue.table, issue.row_index) for name in fields)


def project_problems(report: ProjectCheckReport) -> tuple[InputProblem, ...]:
    basic = tuple(InputProblem(issue, "formal", issue_locations(issue))
                  for issue in (*report.basic.errors, *report.basic.warnings))
    preparation = tuple(InputProblem(item.issue, "formal", issue_locations(item.issue),
                                    item.scope_label, item.operations, item.member_ids, item.zoning)
                        for item in report.preparation)
    return basic + preparation


def draft_problems(issues: tuple[ValidationIssue, ...]) -> tuple[InputProblem, ...]:
    return tuple(InputProblem(issue, "draft", issue_locations(issue)) for issue in issues)
