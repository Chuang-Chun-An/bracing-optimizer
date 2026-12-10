"""Read-only Waler settings presentation; detailed assessment is demand-driven."""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import math
import re
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from .models import DXFImportResult, DoubleSupportSettingsDraft, DXFImportError
from .waler_pair_models import (
    WalerPairDefinition, WalerPairResolution, WalerPairState, WalerPairSettings,
    WalerPairDraftChanges, WalerPairProjection, WalerSourceReference, waler_source_reference,
)
from .waler_pair_projection import bind_waler_pair_sources, resolve_waler_source
from .waler_group_projection import project_waler_groups

if TYPE_CHECKING:
    from .review_workflow import DXFReviewWorkflow


def source_label(ref: WalerSourceReference) -> str:
    return '／'.join(ref.source_handles) + (f' · {ref.subject.identity}' if ref.subject else '')


def pair_status(item: WalerPairResolution, *, assessed: bool = False) -> str:
    if item.state == WalerPairState.EXCLUDED:
        return '自動已排除；可人工新增同組重建'
    if item.state == WalerPairState.DRAFT_REMOVED:
        return '待套用：移除人工配對'
    if item.state == WalerPairState.QUARANTINED:
        return '資料問題：設定已鎖定'
    if item.state in {WalerPairState.UNRESOLVED, WalerPairState.REQUIRES_REVIEW}:
        return '來源待確認' + ('（內容已變更，須明確重建）' if item.state == WalerPairState.REQUIRES_REVIEW else '')
    if item.state == WalerPairState.INVALID:
        if assessed and item.allows_pair_permission and all(issue.layer == 'C' for issue in item.issues):
            return '已辨識為雙圍令，但共同工程資料尚未完成。' + '；'.join(issue.message for issue in item.issues)
        return '目前失效：' + '；'.join(issue.message for issue in item.issues)
    if item.state == WalerPairState.DRAFT_ADDED:
        return '待套用：已設定但共同配置待驗證'
    return '已設定；已辨識為雙圍令。' if assessed and item.current_valid else '已設定但共同配置待驗證'


@dataclass(frozen=True)
class WalerSettingsRow:
    key: str
    pair: WalerPairDefinition | None
    origin: str
    first: str
    second: str
    status: str
    resolution: WalerPairResolution | None = None

    @property
    def removable(self) -> bool:
        return self.resolution is not None and self.resolution.state not in {
            WalerPairState.EXCLUDED, WalerPairState.DRAFT_REMOVED, WalerPairState.QUARANTINED}


def settings_rows(result: DXFImportResult, *, settings: WalerPairSettings | None = None,
                  requires_review: tuple[WalerPairDefinition, ...] | None = None,
                  changes: WalerPairDraftChanges | None = None
                  ) -> tuple[tuple[WalerSettingsRow, ...], WalerPairProjection]:
    """Bind sources only. No contact refresh, engineering qualification or Solver."""
    projection = bind_waler_pair_sources(result, settings if settings is not None else result.waler_pair_settings,
        requires_review=result.waler_pairs_requires_review if requires_review is None else requires_review, draft=changes)
    rows = []
    for item in projection.resolutions:
        if changes and item.pair in changes.added and item.occupies:
            item = replace(item, state=WalerPairState.DRAFT_ADDED)
        members = tuple(resolve_waler_source(result, ref) for ref in item.pair.references)
        safe_names = (item.occupies or item.state == WalerPairState.EXCLUDED) and all(members)
        names = tuple(member.id for member in members) if safe_names else tuple(source_label(ref) for ref in item.pair.references)
        key = hashlib.sha256(repr((item.pair.identity, item.origin)).encode()).hexdigest()
        rows.append(WalerSettingsRow(key, item.pair, item.origin, *names, pair_status(item), item))
    if projection.quarantine.locked and not rows:
        rows.append(WalerSettingsRow('quarantine', None, 'data', '原始設定資料', '—', '資料問題：設定已鎖定'))
    return tuple(rows), projection


def draft_rows(workflow: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft
               ) -> tuple[tuple[WalerSettingsRow, ...], WalerPairProjection]:
    from .pair_settings_transaction import require_settings_baseline
    from .waler_pair_lifecycle import pending_pairs
    require_settings_baseline(workflow, draft)
    settings = draft.waler_changes.apply(workflow.waler_pair_settings) if (
        draft.waler_changes.added or draft.waler_changes.removed or draft.waler_changes.excluded) else workflow.waler_pair_settings
    if workflow.waler_pending_settings.quarantine.locked:
        settings = replace(settings, quarantine=workflow.waler_pending_settings.quarantine)
    result = workflow.world_result
    if draft.unpair_double_walers:
        result = replace(result, double_waler_state=replace(result.double_waler_state,
            suppressed_assemblies=tuple(sorted(set(result.double_waler_state.suppressed_assemblies) | set(draft.unpair_double_walers)))))
    return settings_rows(result, settings=settings, requires_review=pending_pairs(workflow, draft),
                         changes=draft.waler_changes)


def addition_options(workflow: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft
                     ) -> tuple[dict[str, WalerSourceReference], dict[str, str]]:
    _, projection = draft_rows(workflow, draft)
    if projection.quarantine.locked:
        raise DXFImportError('圍令設定資料已鎖定，請先處理原始保存資料。')
    options, unavailable = {}, {}
    for member in workflow.world_result.walers:
        try:
            ref = waler_source_reference(member, workflow.world_result.layer_classification)
        except ValueError:
            continue
        if resolve_waler_source(workflow.world_result, ref) is None:
            continue
        owner = projection.occupancy.owner(ref)
        if owner:
            other = next(r for r in owner.references if r != ref)
            partner = resolve_waler_source(workflow.world_result, other)
            unavailable[member.id] = f'{member.id} 已與 {partner.id if partner else source_label(other)} 設定；請先移除原設定。'
        else:
            options[member.id] = ref
    natural = lambda value: tuple((0, int(part)) if part.isdigit() else (1, part.casefold()) for part in re.split(r'(\d+)', value))
    return dict(sorted(options.items(), key=lambda item: natural(item[0]))), unavailable


class WalerDetails:
    """One private cache, invalidated by the complete Workflow/draft baseline."""
    def __init__(self, workflow: DXFReviewWorkflow) -> None:
        self.workflow = workflow
        self.key = None
        self.projection = None

    def cached(self, draft: DoubleSupportSettingsDraft) -> WalerPairProjection | None:
        if self.key is None:
            return None
        from .pair_settings_transaction import settings_baseline
        return self.projection if self.key == (settings_baseline(self.workflow), draft) else None

    def assessment(self, draft: DoubleSupportSettingsDraft, pair: WalerPairDefinition,
                    origin: str) -> WalerPairResolution | None:
        from .pair_settings_transaction import require_settings_baseline, settings_baseline
        require_settings_baseline(self.workflow, draft)
        key = settings_baseline(self.workflow), draft
        if key != self.key:
            prepared = self.workflow.waler_pair_draft_preparation(draft)
            self.projection = prepared.projection
            self.result = prepared.result
            self.relationships = prepared.relationships
            self.key = key
        return next((item for item in self.projection.resolutions if item.pair == pair and item.origin == origin), None)

    def text(self, draft: DoubleSupportSettingsDraft, row: WalerSettingsRow) -> str:
        if row.pair is None:
            return '原始設定格式未知或損壞；完整資料已保留。圍令設定已鎖定，可取消或暫停保存。'
        assessed = self.assessment(draft, row.pair, row.origin)
        from .waler_pair_engineering import pair_engineering_data
        from bracing_optimizer.application.waler_connection_facts import build_waler_connection_facts
        from bracing_optimizer.domain.member_elevation import format_elevation_m
        result = self.result
        lines = [pair_status(assessed, assessed=True) if assessed else row.status,
                 '來源：' + ('人工' if row.origin == 'manual' else '自動'),
                 '占用：' + ('兩支圍令' if assessed and assessed.occupies else '無'),
                 '顯示群組不代表已通過共同配置驗證。']
        members = tuple(resolve_waler_source(result, ref) for ref in row.pair.references)
        from .waler_pair_relationships import format_member_impact
        assessment = next((a for a in self.relationships if a.pair == row.pair), None)
        if assessment:
            lines.extend(format_member_impact(i) for i in assessment.review_impacts)
        safe = assessed is not None and (assessed.occupies or assessed.state == WalerPairState.EXCLUDED and all(members))
        facts = build_waler_connection_facts(pair_engineering_data(result, tuple(m.id for m in members if m))) if safe else {}
        for ref, member in zip(row.pair.references, members):
            lines.append('來源定位：' + source_label(ref))
            if not safe or member is None:
                lines.append('目前伙伴／工程資料：來源待確認，不猜測。')
                continue
            height = result.elevation_context.reading('waler', member) if result.elevation_context else None
            lines += [f'{member.id}：長度 {math.dist(member.world_start, member.world_end):.3f} mm；中心高程 '
                      + (format_elevation_m(height.value_mm) + ' m' if height and height.is_set else '未知'),
                      f'有效材料：{member.material_spec or "空白（沿正式備援規則）"}；工程線：{member.engineering_line_authority}；接觸狀態：{member.contact_face_state}']
            metadata = member.double_waler
            if metadata:
                lines.append('原證據 assembly：' + metadata.assembly_key + f'；slot {metadata.slot}')
                partners = tuple(item.subject.identity for item in result.double_waler_state.members
                                 if item.assembly_key == metadata.assembly_key and item.subject != metadata.subject)
                lines.append('原證據伙伴 subject：' + (partners[0] if len(partners) == 1 else '未知'))
            refs = facts.get(member.id)
            for role, label in (('strut', '支撐'), ('brace', '斜撐'), ('corner_brace', '角撐')):
                values = sorted({r.member_id + ('（待確認）' if r.pending else '') for r in refs.references if r.role == role}) if refs else []
                lines.append('真實' + label + '關係：' + ('、'.join(values) or ('目前無正式引用' if refs else '未知')))
        if safe and all(members):
            lines.append(f'長差：{abs(math.dist(members[0].world_start, members[0].world_end)-math.dist(members[1].world_start, members[1].world_end)):.3f} mm')
        if assessed:
            lines.extend(f'{issue.layer} · {issue.code}：{issue.message}' for issue in assessed.issues)
        return '\n'.join(lines)


def member_pair_fields(result: DXFImportResult, member_id: str,
                        existing_rows: Mapping[str, Sequence[Mapping[str, Any]]] | None = None) -> dict[str, str]:
    rows, projection = settings_rows(result)
    groups = project_waler_groups(result, existing_rows)
    active = next((row for row in rows if row.resolution and row.resolution.occupies
                   and member_id in row.resolution.member_ids), None)
    if active:
        partner = next(value for value in active.resolution.member_ids if value != member_id)
        return {'SharedLayoutGroup': groups.group_for(member_id), 'WalerPairOrigin': '人工' if active.origin == 'manual' else '自動',
                'WalerPairPartner': partner, 'WalerPairStatus': active.status}
    member = next((m for m in result.walers if m.id == member_id), None)
    try:
        ref = waler_source_reference(member, result.layer_classification)
    except ValueError:
        ref = None
    related = next((row for row in rows if row.pair and ref in row.pair.references), None)
    status = '資料問題：來源待確認' if projection.quarantine.locked else related.status if related else '未配對'
    return {'SharedLayoutGroup': '', 'WalerPairOrigin': ('人工' if related.origin == 'manual' else '自動') if related else '—',
            'WalerPairPartner': '—', 'WalerPairStatus': status}
