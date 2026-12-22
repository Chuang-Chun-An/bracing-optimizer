"""Unconnected core contracts; portable historical geometry is not live scope proof."""
from collections import Counter, defaultdict
from dataclasses import FrozenInstanceError, asdict, replace
import gzip
import hashlib
import json
import math
from pathlib import Path
import unittest

from dxf_import.corner_brace_recognition import (
    _build_canonical_geometry, _canonical_body_measurement_projection,
    _canonical_track_lines, _finite_weighted_offset, assess_corner_brace_relationship,
    select_corner_brace_body_outcome,
)
from dxf_import.corner_brace_visible_support import _supports_for_lines
from dxf_import.geometry import _dot
from dxf_import.models import GeometryTolerances


FIXTURES=Path(__file__).parent/'fixtures/corner_brace_visible_support'

def load_fixture(name):
    with gzip.open(FIXTURES/name,'rt',encoding='utf8') as stream:
        return json.load(stream)

def lines_tuple(lines):
    return tuple(tuple(tuple(point) for point in line) for line in lines)

def geometry(lines,root='corner_brace:SYN'):
    return _build_canonical_geometry(root,('SYN',),_supports_for_lines(lines_tuple(lines)),GeometryTolerances())

def plain(value):
    return json.loads(json.dumps(value,separators=(',',':'),sort_keys=True))

def physical_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


BASE=(((0.,0.),(1500.,0.)),((0.,300.),(1500.,300.)),((0.,0.),(0.,300.)),((1500.,0.),(1500.,300.)))


class CanonicalMeasurementTests(unittest.TestCase):
    def test_float_hypot_tie_does_not_override_exact_longer_root_representative(self):
        shorter=((-31843.595556854278,7604.963522498251),(-30874.50571323811,6635.873678882089))
        longer=((-31733.9940057704,7714.565073582178),(-30764.90416215423,6745.4752299660195))
        self.assertEqual(math.dist(*shorter),math.dist(*longer))
        a,b=(_supports_for_lines((line,))[0] for line in (shorter,longer))
        self.assertGreater(b.squared_length,a.squared_length)
        from dxf_import.corner_brace_recognition import canonical_direction
        for inputs in ((shorter,longer),(longer,shorter)):
            tracks=geometry(inputs).tracks
            self.assertEqual(2,len(tracks))
            self.assertTrue(all(t.canonical_direction==canonical_direction(longer) for t in tracks))

    def test_true_exact_length_tie_uses_geometry_key_and_preserves_legacy_default(self):
        from dxf_import.corner_brace_recognition import canonical_direction, build_corner_brace_rail_tracks, CornerBraceSourceSegment
        horizontal=((0.,0.),(128.03125,0.))
        tilted=((-1.,300.),(126.96875,304.))
        a,b=(_supports_for_lines((line,))[0] for line in (horizontal,tilted))
        self.assertEqual(a.squared_length,b.squared_length)
        self.assertLess(b.geometry_key,a.geometry_key)
        for inputs in ((horizontal,tilted),(tilted,horizontal)):
            tracks=geometry(inputs).tracks
            self.assertEqual(2,len(tracks))
            self.assertTrue(all(t.canonical_direction==canonical_direction(tilted) for t in tracks))
        legacy=build_corner_brace_rail_tracks((CornerBraceSourceSegment('A','H',horizontal),
            CornerBraceSourceSegment('Z','H',tilted)),GeometryTolerances())
        self.assertTrue(all(t.canonical_direction==canonical_direction(horizontal) for t in legacy))

    def test_existing_angle_and_normal_spread_boundaries_are_preserved(self):
        for offset,joint in ((25.,True),(math.nextafter(25.,math.inf),False)):
            tracks=geometry((((0.,0.),(1500.,0.)),((0.,offset),(1500.,offset)))).tracks
            self.assertEqual(joint,any(len(t.fragments)==2 for t in tracks))
        for degrees,joint in ((2.-1e-6,True),(2.,True),(2.+1e-6,False)):
            angle=math.radians(degrees)
            tracks=geometry((((0.,0.),(100.,0.)),((0.,0.),(100.*math.cos(angle),100.*math.sin(angle))))).tracks
            self.assertEqual(joint,any(len(t.fragments)==2 for t in tracks))

    def test_100_seed_survives_real_branch_split_but_gaps_do_not_seed(self):
        result=geometry((((0.,0.),(50.,0.)),((50.,0.),(100.,0.)),((0.,300.),(100.,300.)),((50.,0.),(50.,20.))))
        self.assertEqual(1,len(result.bodies))
        no_seed=geometry((((0.,0.),(49.,0.)),((50.,0.),(99.,0.)),((0.,300.),(99.,300.))))
        self.assertEqual((),no_seed.tracks)

    def test_600_and_8_times_75_have_identical_body_geometry(self):
        base=(((0.,0.),(600.,0.)),((0.,300.),(600.,300.)))
        fragmented=tuple(((float(x),y),(float(x+75),y)) for y in (0.,300.) for x in range(0,600,75))
        a,b=geometry(base),geometry(fragmented)
        self.assertEqual(a,b)
        self.assertEqual(1,len(a.bodies))

    def test_290_width_is_not_a_fragment_vote(self):
        base=(((0.,0.),(1500.,0.)),((0.,20.),(1500.,20.)),((0.,300.),(1500.,300.)))
        a=geometry(base)
        b=geometry((*base,((100.,20.),(400.,20.)),((1500.,0.),(0.,0.))))
        self.assertEqual(a,b)
        self.assertEqual((290.,),tuple(body.rail_separation_mm for body in a.bodies))

    def test_true_finite_length_weight_is_15(self):
        base=(((0.,0.),(300.,0.)),((0.,20.),(900.,20.)),((0.,300.),(900.,300.)))
        result=geometry(base)
        self.assertEqual(15.,_finite_weighted_offset(lines_tuple(base[:2]),(0.,1.)))
        self.assertEqual((285.,),tuple(body.rail_separation_mm for body in result.bodies))

    def test_all_windows_and_pairs_remain_enumerated(self):
        result=geometry(tuple(((0.,y),(1500.,y)) for y in (0.,20.,40.,300.)))
        self.assertEqual(3,len(result.tracks))
        self.assertEqual(3,len(result.pairs))
        self.assertEqual(2,len(result.bodies))
        self.assertEqual(Counter(shared_nonzero_canonical_support=1,retained_body_hypothesis=2),
                         Counter(pair.reason for pair in result.pairs))
        self.assertTrue(select_corner_brace_body_outcome(result.bodies)[1])

    def test_selected_short_supports_are_not_reseeded_or_controlled_by_unselected_seed(self):
        shorts=(((0.,0.),(75.,0.)),((0.,300.),(75.,300.)))
        self.assertEqual((),geometry(shorts).bodies)
        baseline=shorts+(((-3000.,2000.),(-2000.,2000.)),)
        tilted=baseline+(((-5000.,4000.),(-3000.,4030.)),)
        targets=[]
        for lines in (baseline,tilted):
            bodies=[body for body in geometry(lines).bodies
                    if {line for track in body.rail_tracks for line in _canonical_track_lines(track)}==set(shorts)]
            self.assertEqual(1,len(bodies))
            body=bodies[0]
            targets.append((body.canonical_direction,body.canonical_normal,body.midline,body.rail_separation_mm))
        self.assertEqual(targets[0],targets[1])
        self.assertEqual((1.,0.),targets[0][0])

    def test_root_selection_is_unchanged_by_measurement_projection(self):
        result=geometry((((0.,0.),(75.,0.)),((0.,300.),(75.,300.)),
                         ((-5000.,4000.),(-3000.,4030.))))
        before=asdict(result)
        selected_before=select_corner_brace_body_outcome(result.bodies)
        for body in result.bodies:
            projected=_canonical_body_measurement_projection(body,GeometryTolerances())
            self.assertIsNot(projected,body)
            self.assertIsNot(projected.rail_tracks,body.rail_tracks)
        self.assertEqual(before,asdict(result))
        self.assertEqual(selected_before,select_corner_brace_body_outcome(result.bodies))

    def test_frozen_body_view_rejects_mutable_track_alias(self):
        pair=next(pair for pair in geometry(BASE).pairs if pair.measurement is not None)
        view=pair.measurement
        with self.assertRaises(FrozenInstanceError):
            view.width=0
        with self.assertRaises(TypeError):
            replace(view,tracks=list(view.tracks))

    def test_order_reversal_duplicate_and_exact_support_keys_do_not_change_results(self):
        result=geometry(BASE)
        for variant in (BASE+BASE,tuple(reversed(BASE)),tuple(tuple(reversed(line)) for line in BASE),
                        BASE+(((100.,0.),(400.,0.)),)):
            self.assertEqual(result,geometry(variant))

    def test_width_boundaries_remain_open_then_closed(self):
        for width,count in ((250.,0),(math.nextafter(250.,math.inf),1),(600.,1),(600.01,0)):
            self.assertEqual(count,len(geometry((((0.,0.),(1500.,0.)),((0.,width),(1500.,width)))).bodies))

    def test_relationship_coverage_extension_and_slenderness_use_one_measurement_view(self):
        body,=geometry(BASE).bodies
        view=_canonical_body_measurement_projection(body,GeometryTolerances())
        def assess(start,end):
            return assess_corner_brace_relationship(view,waler_source_handles=('W',),strut_source_handles=('S',),
                waler_intersection=(start,150.),strut_intersection=(end,150.),occluding_lines=(),tolerances=GeometryTolerances())
        self.assertTrue(assess(-600.,2100.).hard_valid)
        self.assertEqual((600.,600.),assess(-600.,2100.).per_end_extensions_mm)
        self.assertFalse(assess(-600.01,2100.).hard_valid)
        self.assertEqual((0.5,0.5),assess(-750.,2250.).per_rail_union_coverage)
        self.assertEqual(3.,assess(300.,1200.).expected_slenderness_ratio)
        self.assertTrue(assess(300.,1200.).hard_valid)
        self.assertEqual(300.,body.rail_separation_mm)


def verify_historical_pairs():
    """Preserve the historical contract and prove every B1-only addition."""
    expected_by_root=defaultdict(list)
    for row in load_fixture('pairs.json.gz'):
        expected_by_root[row['root']].append(row)
    actual_rows=[]
    roots=load_fixture('roots.json.gz')
    dispositions={row['physical_support_hash']:row for row in load_fixture('body-delta.json.gz')}
    bodies_seen={}
    actual_tracks=0
    new_tracks=[]
    new_pairs=[]
    for root in roots:
        supports=_supports_for_lines(lines_tuple(root['canonical_lines']))
        result=_build_canonical_geometry(root['root'],tuple(root['handles']),supports,GeometryTolerances())
        actual_tracks+=len(result.tracks)
        expected={json.dumps(row['physical_support'],sort_keys=True):row for row in expected_by_root[root['root']]}
        expected_track_geometry={
            json.dumps(track,sort_keys=True)
            for row in expected.values()
            for track in row['physical_support'][1]
        }
        actual_track_geometry={
            json.dumps(plain(_canonical_track_lines(track)),sort_keys=True):track
            for track in result.tracks
        }
        if not expected_track_geometry <= set(actual_track_geometry):
            raise AssertionError((
                'STOP missing accepted tracks', root['root'],
                len(expected_track_geometry-set(actual_track_geometry)),
            ))
        root_new_track_geometry=set(actual_track_geometry)-expected_track_geometry
        for geometry_key in sorted(root_new_track_geometry):
            track=actual_track_geometry[geometry_key]
            offsets=tuple(
                _dot(point,track.canonical_normal)
                for fragment in track.fragments
                for point in fragment.line
            )
            if max(offsets)-min(offsets)>GeometryTolerances().collinear_tolerance_mm:
                raise AssertionError((
                    'STOP new track exceeds finite endpoint spread',root['root'],track.id,
                ))
            new_tracks.append((root['root'],track.id))
        seen=set()
        for pair in result.pairs:
            key=json.dumps(plain(pair.physical_support),sort_keys=True)
            if key in seen:
                raise AssertionError(('STOP pair enumeration mismatch',root['root'],key))
            seen.add(key)
            if key not in expected:
                pair_track_geometry={
                    json.dumps(track,sort_keys=True)
                    for track in plain(pair.physical_support)[1]
                }
                if not pair_track_geometry & root_new_track_geometry:
                    raise AssertionError((
                        'STOP unexplained new pair',root['root'],key,
                    ))
                new_pairs.append((root['root'],physical_digest(plain(pair.physical_support)),pair.reason))
                continue
            row=expected[key]
            actual={'root':pair.root_key,'physical_support':plain(pair.physical_support),
                    'root_track_directions':plain(pair.root_track_directions),'reason':pair.reason}
            if pair.measurement is not None:
                view=pair.measurement
                actual.update(frame_representative=plain(view.representative),frame_direction=plain(view.direction),
                    frame_normal=plain(view.normal),offsets=plain(view.offsets),width=view.width,
                    selected_max_continuous_length=math.dist(*view.representative),selected_seed_rechecked=False)
            for field,value in actual.items():
                if row[field]!=value:
                    raise AssertionError(('STOP pair contract mismatch',root['root'],row['physical_support_hash'],field,row[field],value))
            actual['physical_support_hash']=row['physical_support_hash']
            actual_rows.append(actual)
            if pair.reason=='retained_body_hypothesis':
                bodies_seen[row['physical_support_hash']]=pair
        if not set(expected)<=seen:
            raise AssertionError(('STOP missing accepted pairs',root['root'],len(set(expected)-seen)))
    if set(bodies_seen)!=set(dispositions):
        raise AssertionError(('STOP raw body delta mismatch',len(bodies_seen),len(dispositions)))
    counts=Counter(dispositions[key]['disposition'] for key in bodies_seen)
    if counts!=Counter(retained=442,new=72):
        raise AssertionError(('STOP raw body disposition mismatch',counts))
    return dict(roots=149,tracks=actual_tracks,pairs=len(actual_rows)+len(new_pairs),
        historical_pairs=len(actual_rows),new_pairs=len(new_pairs),new_tracks=len(new_tracks),
        new_track_roots=dict(Counter(root for root,_track in new_tracks)),raw_bodies=len(bodies_seen),
        dispositions=dict(counts),actual_scope_proved=sum(r['actual_scope_proved'] for r in roots),
        actual_scope_fallback=sum(not r['actual_scope_proved'] for r in roots),rows=actual_rows)


class HistoricalPairLedgerTests(unittest.TestCase):
    def test_all_10071_pairs_and_442_plus_72_body_reasons(self):
        evidence=verify_historical_pairs()
        self.assertEqual(10071,evidence['historical_pairs'])
        self.assertEqual(10560,evidence['pairs'])
        self.assertEqual(1433,evidence['tracks'])
        self.assertEqual(489,evidence['new_pairs'])
        self.assertEqual(24,evidence['new_tracks'])
        self.assertEqual({
            'corner_brace:15A5':3,'corner_brace:178D':2,'corner_brace:181D':2,
            'corner_brace:18AD':2,'corner_brace:18AF':2,'corner_brace:18B1':2,
            'corner_brace:1941':1,'corner_brace:19D1':2,'corner_brace:19D3':2,
            'corner_brace:19D5':2,'corner_brace:19D6':1,'corner_brace:19D7':1,
            'corner_brace:FC2+corner_brace:FC5':1,
            'corner_brace:FC3+corner_brace:FC4':1,
        },evidence['new_track_roots'])
        self.assertEqual({'retained':442,'new':72},evidence['dispositions'])

    def test_historical_oracle_preserves_real_67_82_scope_boundary(self):
        roots=load_fixture('roots.json.gz')
        self.assertEqual(149,len(roots))
        self.assertEqual(67,sum(root['actual_scope_proved'] for root in roots))
        self.assertEqual(82,sum(not root['actual_scope_proved'] for root in roots))
        self.assertTrue(all(root['oracle_scope_assumption_only'] for root in roots))
        self.assertTrue(all(root['actual_scope_reasons'] for root in roots if not root['actual_scope_proved']))


if __name__=='__main__':
    unittest.main()
