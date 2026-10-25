# D2 source binding design issue

Implementation progress: 5/41 tasks complete. Tasks 3.1–3.5 contain work in progress and are not marked complete. No archive or main-spec synchronization performed.

## Reproduced fact

Fixture: `tests.test_dxf_elevation_sources.ElevationSourcePipelineTests` creates two equal, independent closed Waler outlines in the same layer. Initial equivalent-source consolidation produces one canonical Waler with source handles `31|32`; the source catalogue retains alternatives `31` and `32`.

After explicitly changing the canonical Waler to -1.000 m and re-recognizing, the actual observed records were:

```json
{
  "member_source_handles": ["31", "32"],
  "canonical_mm": -1000,
  "terminal_fact_handles": ["31"],
  "terminal_fact_mm": 0
}
```

The inspection wrapped the real importer `_resolve_waler_contact_geometry` and compared its canonical candidate and its retained envelope evidence through the same elevation context. This is a new implementation/design mismatch, separate from the predecessor's unrelated mappingproxy baseline error.

## Why the existing design is insufficient

D2 retains pre-consolidation candidates and forbids guessing or scattering an old combined-source assignment into its constituents. The new context currently looks up complete source keys exactly. It therefore cannot determine which current canonical assignment owns a terminal fact that still carries its original pre-consolidation source key. Keeping independent numeric assignments for both canonical members and source alternatives permits conflicting effective values.

## Proposed amendment within this same change

1. Keep Review assignments as the only elevation truth. Add explicit, versioned source-to-canonical-member bindings produced by proven consolidation provenance, not coordinates, display IDs, list order or a first match.
2. A canonical member edit changes its single assignment. Terminal/envelope/candidate evidence resolves through its recorded canonical owner rather than an obsolete constituent value.
3. Explicitly editing a qualified source alternative performs a staged split of its proven source membership. The selected subject and the remaining source membership are handled in that same user command; this is not an automatic legacy source-key transfer during load.
4. Save the minimum bindings needed for Pause/Resume and validate their unique references. Preserve the existing collision, no-key, moved-source and changed-fingerprint guards; do not guess old bindings.
5. Extend D2/D7, the related persistence delta and tasks 3/5.6 tests in `enforce-same-elevation-connections`. Keep a single change and one implementation phase. Do not alter old Main auxiliary scalar compatibility, Solver scoring/search parameters, or default-zero policy.

Acceptance: reproduce the case above with one consistent -1000 mm effective value for the canonical member's evidence; separately prove that an explicit constituent elevation edit splits the independent sources and round-trips without losing either source.

Apply is paused for artifact correction under `.agents/skills/openspec-apply-change/SKILL.md`: “If implementation reveals issues, pause and suggest artifact updates”.
