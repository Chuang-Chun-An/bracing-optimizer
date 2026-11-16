"""Current dependency-aware typed contexts without weakening public build gates."""

from __future__ import annotations

from functools import wraps

from .elevation_validation import member_eligibility_facts, relation_eligible
from .engineering_constraint_projection import project_traced_constraints
from .project_mapper import ProjectRowMapper
from .solver_input_builder import SupportInputBuilder, WalerInputBuilder


class ResultContextUnavailable(ValueError):
    pass


def _context_errors(function):
    @wraps(function)
    def resolve(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except (ValueError, KeyError, TypeError) as exc:
            raise ResultContextUnavailable(str(exc)) from exc
    return resolve


class CurrentResultContext:
    """Resolve actual dependencies against the whole Project, keeping errors scoped."""

    def __init__(self, project_data):
        self.data = project_data

    def _row(self, table: str, identifier: str):
        field = {"struts": "StrutID", "walers": "WalerID", "braces": "BraceID"}[table]
        rows = [row for row in self.data.rows(table) if str(row.get(field, "")).strip() == identifier]
        if len(rows) != 1:
            raise ResultContextUnavailable(f"{identifier} 不存在或構件編號不唯一。")
        return rows[0]

    def _eligibility(self, table: str, identifier: str) -> None:
        self._row(table, identifier)
        valid, relation, duplicates, shared = member_eligibility_facts(self.data, table, identifier)
        if not valid:
            raise ResultContextUnavailable(f"{identifier} 缺少有效中心高程。")
        if not relation:
            raise ResultContextUnavailable(f"{identifier} 指定圍令不存在、幾何不相接或高程不同。")
        if duplicates:
            raise ResultContextUnavailable("；".join(duplicates))
        if not shared:
            raise ResultContextUnavailable(f"{identifier} 的雙路成員數量、分區或高程不符合共同契約。")

    def _traced(self, identifiers: set[str]) -> None:
        state = self.data.engineering_constraint_sources
        if state is None or not any(record.host_id in identifiers for record in state.fields):
            return
        projection = project_traced_constraints(self.data)
        old = {(record.host_id, record.field): record for record in state.fields if record.host_id in identifiers}
        new = {(record.host_id, record.field): record for record in projection.state.fields if record.host_id in identifiers}
        if old != new:
            raise ResultContextUnavailable("可追溯限制與目前幾何／高程不一致，請先提交相關工程修改。")

    def _domain(self, strut_rows, brace_rows=()):
        # This is a typed dependency projection, not a replacement Project. All
        # qualification and source resolution still use self.data in full.
        return ProjectRowMapper.project(walers=self.data.walers, struts=strut_rows, braces=brace_rows, strict=False)

    @_context_errors
    def support(self, identifier: str):
        row = self._row("struts", identifier)
        group = str(row.get("SharedLayoutGroup", "") or "").strip()
        rows = [item for item in self.data.struts if group and str(item.get("SharedLayoutGroup", "") or "").strip() == group] if group else [row]
        ids = {str(item.get("StrutID", "")).strip() for item in rows}
        from .support_design_settings import design_readiness_issues
        if issues := design_readiness_issues(self.data, rows):
            raise ResultContextUnavailable("；".join(issues))
        for key in ids:
            self._eligibility("struts", key)
        self._traced(ids)
        domain = self._domain(rows)
        if issues := domain.validation_issues():
            raise ResultContextUnavailable("；".join(issues))
        configs = SupportInputBuilder._configs_for_domain(self.data, domain, None)
        return next(config for config in configs if config.support_id == identifier)

    @_context_errors
    def waler(self, identifier: str):
        self._eligibility("walers", identifier)
        from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
        if isinstance(self.data.support_design_settings, MemberDesignSettings):
            if reason := resolve_member_design(self.data.support_design_settings, "waler", identifier).readiness_reason:
                raise ResultContextUnavailable(f"圍令 {identifier}：{reason}")
        struts = [row for row in self.data.struts if identifier in {str(row.get(field, "") or "").strip() for field in ("FromWaler", "ToWaler")}]
        braces = [row for row in self.data.braces if identifier in {str(row.get(field, "") or "").strip() for field in ("FromWaler", "ToWaler")}]
        for table, rows in (("struts", struts), ("braces", braces)):
            for row in rows:
                for endpoint in ("FromWaler", "ToWaler"):
                    if str(row.get(endpoint, "") or "").strip() == identifier and not relation_eligible(self.data, table, row, endpoint):
                        field = "StrutID" if table == "struts" else "BraceID"
                        raise ResultContextUnavailable(f"{row.get(field)} 與 {identifier} 的必要連接／高程無法確認。")
        self._traced({str(row.get("StrutID", "")).strip() for row in struts})
        return WalerInputBuilder._build_prepared(self.data, domain=self._domain(struts, braces),
                                                  target_ids=frozenset({identifier}))[identifier]

    @_context_errors
    def zone(self, zoning: str):
        rows = [row for row in self.data.struts if str(row.get("Zoning", "") or "").strip() == zoning]
        domain = self._domain(rows)
        # Geometry needs every formal row, including members with no selected
        # plan; local configuration failures never remove a row from ordering.
        return SupportInputBuilder._build_adjacency_contract(domain, domain.struts, zoning, (),
                                                              allow_missing_configs=True)
