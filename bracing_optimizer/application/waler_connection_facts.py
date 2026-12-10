"""Current formal Waler relationships, independent of generated joint stations."""
from __future__ import annotations

from dataclasses import dataclass

from .elevation_validation import relation_eligible
from .project_data import ProjectDataModel


@dataclass(frozen=True)
class WalerConnectionReference:
    role: str
    member_id: str
    endpoint: str
    source_key: str = ""
    pending: bool = False


@dataclass(frozen=True)
class WalerConnectionFacts:
    waler_id: str
    references: tuple[WalerConnectionReference, ...] = ()

    @property
    def has_connections(self) -> bool:
        return any(not reference.pending for reference in self.references)

    @property
    def pending(self) -> bool:
        return any(reference.pending for reference in self.references)


def build_waler_connection_facts(data: ProjectDataModel) -> dict[str, WalerConnectionFacts]:
    """Project references and traceable corner contributions without DXF access.

    A supplied but currently ineligible reference stays pending. Empty forbidden
    points, a missing DXF document, and an inactive contribution cannot erase it.
    """
    references: dict[str, set[WalerConnectionReference]] = {
        str(row.get("WalerID", "")).strip(): set() for row in data.walers
    }
    for table, id_field, role in (("struts", "StrutID", "strut"), ("braces", "BraceID", "brace")):
        for row in data.rows(table):
            for endpoint in ("FromWaler", "ToWaler"):
                target = str(row.get(endpoint, "") or "").strip()
                if target in references:
                    eligible = relation_eligible(data, table, row, endpoint if role == "strut" else None)
                    references[target].add(WalerConnectionReference(
                        role, str(row.get(id_field, "")).strip(), endpoint, pending=not eligible))
    state = data.engineering_constraint_sources
    if state is not None:
        hosts = {str(row.get("StrutID", "")).strip(): row for row in data.struts}
        corners = {source.key: source for source in state.sources if source.role == "corner_brace"}
        represented = set()
        active_sources = {contribution.source_key for record in state.fields
                          for contribution in record.contributions if contribution.status == "active"}
        for record in state.fields:
            if record.field not in {"FromBraceToWalerStartLen", "FromBraceToWalerEndLen",
                                    "ToBraceToWalerStartLen", "ToBraceToWalerEndLen"}:
                continue
            endpoint = "FromWaler" if record.field.startswith("From") else "ToWaler"
            row = hosts.get(record.host_id)
            for contribution in record.contributions:
                source = corners.get(contribution.source_key)
                if source is None:
                    continue
                # Inactive alternative fields are investigation, not additional
                # connections. A uniquely adopted attachment may populate only
                # one of four fields; the other three do not become pending.
                # An explicit target without any active attachment is retained
                # by the pending-source fallback below.
                if contribution.status != "active" and source.key in active_sources:
                    continue
                if contribution.status != "active" and not source.target_waler_id:
                    continue
                target = source.target_waler_id or (str(row.get(endpoint, "") or "").strip() if row else "")
                if target not in references:
                    continue
                represented.add(source.key)
                eligible = (row is not None and str(row.get(endpoint, "") or "").strip() == target
                            and relation_eligible(data, "struts", row, endpoint)
                            and contribution.status == "active" and not source.disabled_reason)
                references[target].add(WalerConnectionReference(
                    "corner_brace", record.host_id, endpoint, source.key, not eligible))
        for key, source in corners.items():
            if key not in represented and source.target_waler_id in references:
                references[source.target_waler_id].add(WalerConnectionReference(
                    "corner_brace", source.target_strut_id, "", key, True))
    return {identifier: WalerConnectionFacts(identifier, tuple(sorted(items, key=lambda reference: (
                reference.role, reference.member_id, reference.endpoint, reference.source_key, reference.pending))))
            for identifier, items in references.items()}
