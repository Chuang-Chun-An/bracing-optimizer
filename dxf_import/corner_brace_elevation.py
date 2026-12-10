"""Private single-operation CornerBrace elevation owner projection.

Only ordinary existing source bindings leave this call. Raw/leaf/authority
views and the operation token are borrowed and never retained by a result.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, replace
import json
import struct

from .member_elevations import elevation_identity
from .source_exclusion import canonical_source_identity


def _finite_rails(body):
    from .corner_brace_visible_support import _supports_for_lines
    selected = body['selected_track_ids']
    tracks = tuple(t for t in body['rail_tracks'] if t['id'] in selected)
    if len(selected) != 2 or len(set(selected)) != 2 or len(tracks) != 2:
        return None
    return tuple(sorted(tuple(sorted((s.line_key, s.start, s.end) for s in _supports_for_lines(
        tuple(tuple(tuple(p) for p in f['line']) for f in track['fragments'])))) for track in tracks))


def _relationship(relationship):
    if not relationship or not relationship['hard_valid']:
        return None
    waler, strut = relationship['waler_source_handles'], relationship['strut_source_handles']
    if not waler or not strut:
        return None
    subject = relationship.get('waler_subject')
    return (canonical_source_identity('waler', waler), canonical_source_identity('strut', strut),
            json.dumps(subject, sort_keys=True, separators=(',', ':')))


def _source_bits(sources, handles):
    output = []
    for source in sources:
        if source['role'] != 'corner_brace' or source['source_handle'] not in handles:
            continue
        points = source['points']
        lines = tuple(zip(points, points[1:]))
        if source['closed'] and len(points) > 2:
            lines += ((points[-1], points[0]),)
        output.extend((source['source_handle'], tuple(tuple(struct.pack('>d', v) for v in p) for p in line))
                      for line in lines)
    return Counter(output)


def _target(member, sources, views, *, operation, fingerprint):
    from .corner_brace_replay_trace import _CornerBraceReplayTrace, _corner_brace_replay_body_trace_valid
    from .recognition import _CornerBraceBodyProvenanceView, _corner_brace_body_provenance_valid
    body = member.get('body_geometry_evidence')
    relationship = _relationship(member.get('relationship_assessment'))
    if body is None or relationship is None:
        return None
    handles = tuple(member['source_handles'])
    matches = tuple(v for v in views if (
        isinstance(v, _CornerBraceReplayTrace) and v.root_key == body['group_key']
        or isinstance(v, _CornerBraceBodyProvenanceView) and v.body.signature == body['signature']))
    if len(matches) != 1:
        return None
    view = matches[0]
    from .corner_brace_scope import _physical_source_scope_identity, _scope_mapping_authority_known
    if view.source_fingerprint != fingerprint or not _scope_mapping_authority_known(view.context):
        return None
    if isinstance(view, _CornerBraceReplayTrace):
        # A saved body projection contains no new raw IDs. Validate its exact
        # finite rails using the current body record supplied by the caller.
        current_body = _body_from_payload(body)
        if current_body is None or not _corner_brace_replay_body_trace_valid(
                view, current_body, operation=operation, _elevation_owner=True):
            return None
        raw = view.raw
        context = view.context
        scope = _physical_source_scope_identity(raw, context, fingerprint)
    else:
        if (view.operation is not operation or asdict(view.body) != body
                or not _corner_brace_body_provenance_valid(view)):
            return None
        raw = view.bundle.raw
        scope = view.scope_identity
    actual = Counter((r.source_handle, tuple(tuple(struct.pack('>d', v) for v in p) for p in r.line)) for r in raw)
    if actual != _source_bits(sources, handles):
        return None
    return (body['group_key'], scope, 'corner_brace_body', _finite_rails(body), relationship)


def _produce_corner_brace_elevation_bindings(current, records, *, _saved_result=None,
        _saved_state=None, _saved_views=(), _current_views=(), _operation=None):
    """Emit bijective proven aliases through DXFImportResult's existing port.

    Saved state supplies physical facts only; all raw provenance comes from
    actual Importer views. No failed/ambiguous mapping emits a binding.
    """
    if (_operation is None or type(records) is not tuple
            or type(_saved_views) is not tuple or type(_current_views) is not tuple):
        return current
    corner_records = tuple(r for r in records if r.role == 'corner_brace')
    if not corner_records:
        return current
    current = _reprove_existing_physical_bindings(current, corner_records,
        saved_result=_saved_result, views=_current_views, operation=_operation)
    def finish(value):
        return _project_catalogue_elevation_owners(
            value, corner_records, views=_current_views, operation=_operation,
        )
    live_keys = {elevation_identity('corner_brace', m) for m in current.corner_braces}
    if all(r.identity in live_keys for r in corner_records):
        return finish(current)  # Preserve the result, then project proven catalogue aliases.
    if _saved_result is not None:
        saved_members = tuple(asdict(m) for m in _saved_result.corner_braces)
        saved_sources = tuple(asdict(s) for s in _saved_result.source_geometry)
        fingerprint = _saved_result.source_fingerprint
        saved_walers = tuple(asdict(m) for m in _saved_result.walers)
        saved_struts = tuple(asdict(m) for m in _saved_result.struts)
    else:
        state = _saved_state or {}
        saved_members = tuple(state.get('converted', {}).get('corner_braces', ()))
        saved_sources = tuple(state.get('source_geometry', ()))
        fingerprint = state.get('source_fingerprint')
        saved_walers = tuple(state.get('converted', {}).get('walers', ()))
        saved_struts = tuple(state.get('converted', {}).get('struts', ()))
    if not fingerprint or fingerprint != current.source_fingerprint:
        return finish(current)
    current_members = tuple((elevation_identity('corner_brace', m), asdict(m)) for m in current.corner_braces)
    sources = tuple(asdict(s) for s in current.source_geometry)
    def relationship_valid(member, walers, struts):
        rel = member.get('relationship_assessment')
        key = _relationship(rel)
        if key is None:
            return False
        return (sum(canonical_source_identity('waler', w['source_handles']) == key[0]
                    and json.dumps(w.get('split_subject'), sort_keys=True, separators=(',', ':')) == key[2]
                    for w in walers) == 1
                and sum(canonical_source_identity('strut', s['source_handles']) == key[1] for s in struts) == 1)
    current_walers = tuple(asdict(w) for w in current.walers)
    current_struts = tuple(asdict(s) for s in current.struts)
    current_targets = tuple((identity, _target(member, sources, _current_views,
        operation=_operation, fingerprint=fingerprint)) for identity, member in current_members
        if relationship_valid(member, current_walers, current_struts))
    proposals = []
    for record in records:
        if record.role != 'corner_brace':
            continue
        old_members = tuple(m for m in saved_members if _saved_identity(m) == record.identity)
        if len(old_members) != 1 or not relationship_valid(old_members[0], saved_walers, saved_struts):
            continue
        target = _target(old_members[0], saved_sources, _saved_views, operation=_operation, fingerprint=fingerprint)
        if target is None:
            continue
        matches = tuple(identity for identity, other in current_targets if other == target)
        if len(matches) == 1:
            proposals.append((record.identity, matches[0]))
    old_counts, new_counts = Counter(a for a, _ in proposals), Counter(b for _, b in proposals)
    bindings = dict(current.source_elevation_bindings)
    record_keys = {r.identity for r in records}
    aliases = {}
    for old, new in proposals:
        if (old != new and old_counts[old] == new_counts[new] == 1
                and old not in bindings and new not in record_keys):
            bindings[old] = new
            aliases[old] = new
    if not aliases:
        return finish(current)
    from .elevation_context import ElevationContext
    context = current.elevation_context or ElevationContext(tuple(records))
    context = replace(context, records=tuple(replace(r, identity=aliases[r.identity])
        if r.identity in aliases else r for r in context.records)).with_bindings(aliases.items())
    return finish(replace(
        current,
        source_elevation_bindings=tuple(sorted(bindings.items())),
        elevation_context=context,
    ))


def _project_catalogue_elevation_owners(current, records, *, views, operation):
    """Keep an existing qualified-source owner separate from the formal owner.

    The B/C source catalogue used CORE-BODY's exact physical-support key before
    the formal consumer projected its signature. Reproduce that EXISTING key
    from a current, fully traced catalogue body; do not run a recognizer or
    interpret a fragment ID as authority. No new identity or persisted alias is
    created. The actual saved record, source fingerprint and protected raw
    trace are all required, and a key must name exactly one current source.
    """
    from .corner_brace_recognition import _canonical_track_lines, _stable_hash
    from .corner_brace_replay_trace import _CornerBraceReplayTrace, _corner_brace_replay_body_trace_valid
    record_table = {r.identity: r for r in records}
    if len(record_table) != len(records):
        return current
    proposals = []
    for index, (role, member) in enumerate(current.source_member_catalogue):
        body = getattr(member, 'body_geometry_evidence', None)
        if role != 'corner_brace' or body is None:
            continue
        matches = tuple(v for v in views if isinstance(v, _CornerBraceReplayTrace)
            and v.root_key == body.group_key)
        if len(matches) != 1:
            continue
        view = matches[0]
        if (view.source_fingerprint != current.source_fingerprint
                or not _corner_brace_replay_body_trace_valid(view, body,
                    operation=operation, _elevation_owner=True)
                or Counter((r.source_handle, tuple(tuple(struct.pack('>d', v) for v in p)
                    for p in r.line)) for r in view.raw)
                    != _source_bits(tuple(asdict(s) for s in current.source_geometry), member.source_handles)):
            continue
        physical = (body.group_key, tuple(sorted(_canonical_track_lines(t) for t in body.rail_tracks)))
        projected = replace(member, body_geometry_evidence=replace(body,
            signature='CORE-BODY:' + _stable_hash(physical)))
        identity = elevation_identity(role, projected)
        record = record_table.get(identity)
        if (record is None or record.source_identity != canonical_source_identity(role, member.source_handles)
                or record.group != 'primary_support'):
            continue
        proposals.append((index, identity, replace(projected, id=f'source:{identity}')))
    counts = Counter(identity for _, identity, _ in proposals)
    replacements = {index: member for index, identity, member in proposals if counts[identity] == 1}
    if not replacements:
        return current
    catalogue = tuple((role, replacements.get(index, member))
        for index, (role, member) in enumerate(current.source_member_catalogue))
    current = replace(current, source_member_catalogue=catalogue)

    # A protected restore may retain the legacy runtime Body signature while
    # the operation's traced catalogue still proves the pre-existing CORE Body
    # owner. Bind only a complete, bijective finite-rail match plus a live valid
    # relationship; source handles alone never authorize an elevation transfer.
    def subject(member, *, require_relationship):
        body = getattr(member, 'body_geometry_evidence', None)
        assessment = getattr(member, 'relationship_assessment', None)
        relationship = _relationship(asdict(assessment) if assessment is not None else None)
        if body is None or (require_relationship and relationship is None):
            return None
        return (
            body.group_key,
            canonical_source_identity('corner_brace', member.source_handles),
            _finite_rails(asdict(body)),
        )

    owners = tuple(
        (elevation_identity(role, member), subject(member, require_relationship=False))
        for role, member in catalogue
        if role == 'corner_brace'
        and elevation_identity(role, member) in record_table
        and subject(member, require_relationship=False) is not None
    )
    live = tuple(
        (elevation_identity('corner_brace', member), subject(member, require_relationship=True))
        for member in current.corner_braces
        if elevation_identity('corner_brace', member) is not None
        and subject(member, require_relationship=True) is not None
    )
    owner_counts = Counter(value for _, value in owners)
    live_counts = Counter(value for _, value in live)
    existing = dict(current.source_elevation_bindings)
    aliases = {
        identity: owner
        for identity, value in live
        for owner, owner_value in owners
        if value == owner_value
        and identity != owner
        and identity not in record_table
        and identity not in existing
        and not any(
            target == identity and source in record_table
            for source, target in existing.items()
        )
        and owner_counts[value] == live_counts[value] == 1
    }
    if not aliases:
        return current
    bindings = dict(existing)
    bindings.update(aliases)
    context = current.elevation_context
    if context is None:
        return current
    return replace(
        current,
        source_elevation_bindings=tuple(sorted(bindings.items())),
        elevation_context=context.with_bindings(aliases.items()),
    )


def _reprove_existing_physical_bindings(current, records, *, saved_result, views, operation):
    """Re-emit existing owner trace only after this operation proves its target.

    This does not move any assignment or manufacture an alias. A prior physical
    source binding already names an existing exact current formal owner. Its
    full finite payload, unchanged input and current protected source trace
    must agree. Operation objects never leave this call.
    """
    from .recognition import _corner_brace_physical_target
    context = current.elevation_context
    if context is None:
        return current
    record_table = {r.identity: r for r in records}
    bindings = dict(current.source_elevation_bindings)
    members = tuple((elevation_identity('corner_brace', m), m) for m in current.corner_braces)
    for source, owner in context.source_bindings:
        record = record_table.get(owner)
        matches = tuple(m for identity, m in members if identity == owner)
        if (source in bindings or source in record_table or record is None or len(matches) != 1
                or record.status not in {'active', 'dormant'}):
            continue
        member = matches[0]
        if record.source_identity != canonical_source_identity('corner_brace', member.source_handles):
            continue
        payload_member = asdict(member)
        relationship = _relationship(payload_member.get('relationship_assessment'))
        if (relationship is None
                or sum(canonical_source_identity('waler', w.source_handles) == relationship[0]
                    and json.dumps(asdict(w).get('split_subject'), sort_keys=True, separators=(',', ':')) == relationship[2]
                    for w in current.walers) != 1
                or sum(canonical_source_identity('strut', s.source_handles) == relationship[1]
                    for s in current.struts) != 1):
            continue
        target = _target(payload_member, tuple(asdict(s) for s in current.source_geometry), views,
            operation=operation, fingerprint=current.source_fingerprint)
        if target is None:
            continue
        # Parse a versioned physical payload, never a raw/computed ID prefix.
        try:
            root, signature = json.loads(source)
            if not isinstance(signature, str) or not signature.startswith('BODY-PHYSICAL-V1:'):
                continue
            payload = json.loads(signature[len('BODY-PHYSICAL-V1:'):])
            if (not isinstance(payload, list) or len(payload) != 5 or payload[0] != 1
                    or payload[3] != 'corner_brace_body' or not isinstance(payload[2], list)
                    or not payload[2] or any(not isinstance(p, str) or not p for p in payload[2])):
                continue
            scope = tuple(payload[2])
        except (ValueError, TypeError, IndexError):
            continue
        body = member.body_geometry_evidence
        if (root != body.group_key or not scope or scope[0] != current.source_fingerprint
                or json.loads(json.dumps(_corner_brace_physical_target(body, scope_identity=scope).payload)) != payload):
            continue
        if saved_result is not None:
            old = tuple(m for m in saved_result.corner_braces
                if elevation_identity('corner_brace', m) in {source, owner})
            if old and (len(old) != 1 or _relationship(asdict(old[0]).get('relationship_assessment'))
                    != _relationship(payload_member.get('relationship_assessment'))):
                continue
        bindings[source] = owner
    if bindings == dict(current.source_elevation_bindings):
        return current
    return replace(current, source_elevation_bindings=tuple(sorted(bindings.items())))


def _saved_identity(member):
    # Delegate identity semantics to the existing function; do not parse IDs.
    from types import SimpleNamespace
    proxy = SimpleNamespace(**{k: v for k, v in member.items() if k not in ('body_geometry_evidence', 'repair_provenance')})
    body = member.get('body_geometry_evidence')
    proxy.body_geometry_evidence = SimpleNamespace(signature=body['signature']) if body else None
    if member.get('repair_provenance') is not None:
        # Existing manual subjects remain on their original consumer/key.
        return None
    proxy.repair_provenance = None
    return elevation_identity('corner_brace', proxy)


def _body_from_payload(payload):
    """Read existing immutable body fields; never synthesize raw provenance."""
    from .models import CornerBraceBodyGeometryEvidence, CornerBraceRailTrackEvidence, CornerBraceRailFragmentEvidence
    def freeze(v):
        return tuple(freeze(x) for x in v) if isinstance(v, (tuple, list)) else v
    def fragment(f):
        return CornerBraceRailFragmentEvidence(**{k: freeze(v) for k, v in f.items()})
    fields = {k: freeze(v) for k, v in payload.items()}
    fields['fragments'] = tuple(fragment(f) for f in payload['fragments'])
    fields['rail_tracks'] = tuple(CornerBraceRailTrackEvidence(**{
        **{k: freeze(v) for k, v in t.items()},
        'fragments': tuple(fragment(f) for f in t['fragments'])}) for t in payload['rail_tracks'])
    return CornerBraceBodyGeometryEvidence(**fields)
