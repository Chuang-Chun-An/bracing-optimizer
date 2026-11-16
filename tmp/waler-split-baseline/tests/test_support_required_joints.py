from __future__ import annotations
from tests.elevation_fixtures import same_plane_project

import contextlib
import copy
import io
import json
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import Mock

from tests.support_comparison_fixtures import make_declared_solution, build_declared_solution
from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_data import ProjectDataModel, stage_support_required_joints
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from bracing_optimizer.domain.support_required_joints import (
    EMPTY_REQUIRED_JOINTS, RequiredJointSetting, empty_required_joint_data, required_joints_from_data,
    evaluate_required_joints, validate_required_joint_target_directions,
)


def settings(*items):
    values = empty_required_joint_data()
    for slot, (position, side) in enumerate(items):
        values[slot] = {"position": position, "jack_side": side}
    return required_joints_from_data(values)


class RequiredJointTargetDirectionTests(unittest.TestCase):
    def test_single_jack_direction_table_and_screenshot(self):
        for position, side, targets, expected in (
            (5000, "inside", (2,), True),
            (10000, "outside", (1,), True),
            (10000, "inside", (1,), False),
            (5000, "outside", (2,), False),
            (10000, "inside", (2,), False),
            (7700, "inside", (2,), False),
        ):
            with self.subTest(position=position, side=side, targets=targets):
                result = validate_required_joint_target_directions(
                    settings((position, side)), targets, [7700, 13600])
                self.assertEqual(bool(result), expected)
                if expected:
                    self.assertEqual(result[0].required_position, position)
                    self.assertEqual(result[0].existing_targets, ((0, targets[0]),))

    def test_two_jacks_use_at_least_one_match_in_both_directions(self):
        for side in ("inside", "outside"):
            self.assertEqual(validate_required_joint_target_directions(
                settings((6000, side)), (1, 3), [4000, 8000]), ())
        result = validate_required_joint_target_directions(
            settings((2000, "inside")), (2, 2), [4000, 8000])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].existing_targets, ((0, 2), (1, 2)))
        self.assertIn("目標第 2、2 區皆位於斷點後方", result[0].message)
        outside = validate_required_joint_target_directions(
            settings((9000, "outside")), (1, 1), [4000, 8000])
        self.assertEqual(len(outside), 1)
        self.assertIn("目標第 1、1 區皆位於斷點前方", outside[0].message)

    def test_slots_are_independent_and_different_targets_can_satisfy_them(self):
        self.assertEqual(validate_required_joint_target_directions(
            settings((6000, "inside"), (6500, "outside")), (1, 3), [4000, 8000]), ())
        self.assertEqual(validate_required_joint_target_directions(
            settings((2000, "outside"), (None, "any"), (6000, "inside")),
            (2,), [4000, 8000]), ())
        slots = settings((9000, "outside"), (None, "any"), (2000, "inside"))
        result = validate_required_joint_target_directions(slots, (2, 2), [4000, 8000])
        self.assertEqual([item.slot_index for item in result], [0, 2])
        self.assertEqual([item.required_position for item in result], [9000, 2000])

    def test_only_existing_targets_count_and_empty_set_is_not_a_conflict(self):
        slots = settings((2000, "inside"))
        self.assertEqual(validate_required_joint_target_directions(slots, (3,), [4000]), ())
        result = validate_required_joint_target_directions(slots, (2, 3), [4000])
        self.assertEqual(result[0].existing_targets, ((0, 2),))
        self.assertEqual(validate_required_joint_target_directions(
            settings((2000, "outside")), (2, 3), [4000]), ())
        self.assertEqual(validate_required_joint_target_directions(slots, (1,), []), ())

    def test_any_blank_and_source_are_preserved(self):
        slots = settings((2000, "any"), (None, "any"), (3000, "inside"))
        targets, piles = [2, 2], [4000, 8000]
        before = copy.deepcopy((slots, targets, piles))
        result = validate_required_joint_target_directions(slots, targets, piles)
        self.assertEqual([item.slot_index for item in result], [2])
        self.assertEqual((slots, targets, piles), before)
        with self.assertRaises(AttributeError):
            result[0].slot_index = 0

    def test_passing_direction_does_not_bypass_precise_side_or_joint_rules(self):
        slots = settings((5000, "inside"))
        self.assertFalse(validate_required_joint_target_directions(slots, (1,), []))
        result = evaluate_required_joints(slots, [
            ("steel", 4500), ("jack", 600), ("steel", 5000)], [], 10180)
        self.assertEqual(result.side_issues[0].code, "invalid_required_joint_jack_side")
        self.assertEqual(result.joint_issues[0].code, "missing_required_joint")


class RequiredJointSlotTests(unittest.TestCase):
    def test_fixed_slots_keep_position_side_and_blank_identity(self):
        model = same_plane_project(struts=[{"StrutID": "S1"}, {"StrutID": "S2"}])
        slots = [{"position": "10000", "jack_side": "outside"},
                 {"position": "", "jack_side": ""}, {"position": "4500", "jack_side": "inside"}]
        draft = stage_support_required_joints(model.struts[0], slots)
        self.assertEqual(draft["RequiredJoints"], [
            {"position": 10000, "jack_side": "outside"},
            {"position": None, "jack_side": "any"},
            {"position": 4500, "jack_side": "inside"},
        ])
        self.assertEqual(model.struts[0]["RequiredJoints"], empty_required_joint_data())
        model.struts[0]["RequiredJoints"][0]["position"] = 5000
        self.assertIsNone(model.struts[1]["RequiredJoints"][0]["position"])

    def test_invalid_draft_is_atomic_and_does_not_accept_a_free_list(self):
        row = same_plane_project(struts=[{"StrutID": "S1"}]).struts[0]
        original = copy.deepcopy(row)
        for bad in ("4500,6000", 4500.0, True, 0, -1, "nan"):
            slots = empty_required_joint_data()
            slots[0] = {"position": 3000, "jack_side": "inside"}
            slots[2] = {"position": bad, "jack_side": "any"}
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stage_support_required_joints(row, slots)
            self.assertEqual(row, original)
        slots = empty_required_joint_data()
        slots[0]["position"] = slots[2]["position"] = 5000
        with self.assertRaises(ValueError):
            stage_support_required_joints(row, slots)

    def test_runtime_clear_resets_side_but_storage_never_repairs_it(self):
        row = same_plane_project(struts=[{"StrutID": "S1"}]).struts[0]
        slots = empty_required_joint_data()
        slots[0] = {"position": None, "jack_side": "outside"}
        self.assertEqual(stage_support_required_joints(row, slots)["RequiredJoints"], empty_required_joint_data())
        with self.assertRaises(ValueError):
            required_joints_from_data(slots)
        slots[0]["jack_side"]="unknown"
        with self.assertRaises(ValueError):
            stage_support_required_joints(row,slots)

    def test_nominal_endpoint_is_rejected_without_rounding_the_position(self):
        row = same_plane_project(struts=[{"StrutID": "S1", "StartX": 0, "StartY": 0,
                                      "EndX": 10780.4, "EndY": 0}]).struts[0]
        slots = empty_required_joint_data()
        slots[0]["position"] = 10780
        with self.assertRaises(ValueError):
            stage_support_required_joints(row, slots)
        slots[0]["position"] = 4780
        self.assertEqual(stage_support_required_joints(row, slots)["RequiredJoints"][0]["position"], 4780)

    def test_typed_builder_preserves_own_settings(self):
        model = same_plane_project(struts=[{"StrutID": "S1", "StartX": 0, "StartY": 0,
            "EndX": 12000, "EndY": 0, "RequiredJoints": [
                {"position": 10000, "jack_side": "outside"},
                {"position": None, "jack_side": "any"}, {"position": 4500, "jack_side": "inside"}]}])
        config = SupportInputBuilder().build_one(model, "S1")
        self.assertEqual(config.required_joints, settings((10000, "outside"), (None, "any"), (4500, "inside")))


class EmptyRequiredJointRegressionTests(unittest.TestCase):
    def test_prechange_candidates_and_global_outcomes_are_exact(self):
        cases = json.loads((Path(__file__).parent / "fixtures/support_required_joints_baseline.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(config=case["config"]), contextlib.redirect_stdout(io.StringIO()):
                config = support.SupportConfig(**case["config"])
                plans = support.generate_single_support_candidates(config)
                actual = json.loads(json.dumps([asdict(plan) for plan in plans]))
                self.assertEqual(actual, case["candidates"])
                result = support.build_global_solution([plans], beam_width=100)
                actual_global = json.loads(json.dumps(asdict(result)))
                self.assertEqual(actual_global, case["global"])


class RequiredJointIngressTests(unittest.TestCase):
    def test_cad_geometry_update_preserves_slots_and_copy_is_independent(self):
        from tests.test_cad_builder_integration import CADBuilderIntegrationTests
        from bracing_optimizer.infrastructure.cad_builder import CadEventMapper
        fixture=CADBuilderIntegrationTests()
        walers,row=fixture.project_geometry()
        row["RequiredJoints"]=[{"position":750,"jack_side":"outside"},
            {"position":None,"jack_side":"any"},{"position":250,"jack_side":"inside"}]
        before=copy.deepcopy(row)
        mapped=CadEventMapper.map_command(fixture.update_event(start=(200,0),end=(200,1000)),
            {"walers":walers,"struts":[row],"braces":[]})
        self.assertEqual(mapped.row["RequiredJoints"],row["RequiredJoints"])
        mapped.row["RequiredJoints"][0]["jack_side"]="any"
        self.assertEqual(row,before)

    def test_shared_builder_keeps_six_local_points_and_lane_order_is_equivalent(self):
        from tests.test_solver_input_builder import SupportInputBuilderTests
        rows=[{"StrutID":"A","StartX":0,"StartY":900,"EndX":10000,"EndY":900,
               "SharedLayoutGroup":"G1","RequiredJoints":[{"position":r,"jack_side":"any"} for r in (2000,4000,6000)]},
              {"StrutID":"B","StartX":0,"StartY":1100,"EndX":10004,"EndY":1100,
               "SharedLayoutGroup":"G1","RequiredJoints":[{"position":r,"jack_side":"outside"} for r in (3000,5000,7000)]}]
        keys=[]
        for ordered in (rows,list(reversed(rows))):
            model=SupportInputBuilderTests._geometry_model(ordered)
            before=model.to_case_data()
            zone=SupportInputBuilder().build_zone(model,"Z1")
            cfg=zone.units[0].configs[0]
            members=cfg.required_joint_contexts
            self.assertEqual({s.position for c in members for s in c.required_joints},{2000,3000,4000,5000,6000,7000})
            self.assertEqual({c.support_id:tuple(s.jack_side for s in c.required_joints) for c in members},
                             {"A":("any",)*3,"B":("outside",)*3})
            self.assertEqual(model.to_case_data(),before)
            keys.append(support.get_support_config_key(cfg))
        self.assertEqual(*keys)


class RequiredJointMainSettingsTests(unittest.TestCase):
    def test_three_columns_two_rows_atomic_apply_and_selection(self):
        import tkinter as tk
        from main import SupportInputApp
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        self.addCleanup(root.destroy)
        app = SupportInputApp(root)
        def cancel_pending_callbacks():
            # Finish Matplotlib's canvas-owned idle draw before root cleanup;
            # root.after_cancel would delete its Tcl command from the wrong owner.
            root.update_idletasks()
            for callback_id in root.tk.call("after","info"):
                root.after_cancel(callback_id)
        self.addCleanup(cancel_pending_callbacks)
        app.struts = same_plane_project(struts=[{"StrutID": "S1"}, {"StrutID": "S2"}]).struts
        app._handle_input_data_changed = Mock()
        self.assertEqual(len(app.required_joint_vars), 3)
        self.assertTrue(all(str(entry.cget("state")) == "disabled" for entry, _ in app.required_joint_widgets))
        app._load_strut_detail(0)
        position, side = app.required_joint_vars[2]
        position.set("5000")
        app.required_joint_widgets[2][0].event_generate("<FocusOut>")
        root.update()
        self.assertEqual(str(app.required_joint_widgets[2][1].cget("state")),"readonly")
        side.set("以外")
        self.assertFalse(app._commit_required_joint_settings())
        self.assertEqual(app.struts[0]["RequiredJoints"], empty_required_joint_data())
        self.assertTrue(app._apply_engineering_draft())
        self.assertEqual(app.struts[0]["RequiredJoints"][2], {"position": 5000, "jack_side": "outside"})
        self.assertFalse(app._commit_required_joint_settings())
        self.assertEqual(app._handle_input_data_changed.call_count, 0)
        self.assertTrue(app.project_dirty)
        app._load_strut_detail(1)
        self.assertEqual(app.required_joint_vars[2][0].get(), "")
        self.assertEqual(app.required_joint_vars[2][1].get(), "不限")
        app.required_joint_vars[0][0].set("3000")
        app.required_joint_vars[2][0].set("bad")
        self.assertFalse(app._commit_required_joint_settings())
        self.assertFalse(app._apply_engineering_draft())
        self.assertEqual(app.struts[1]["RequiredJoints"], empty_required_joint_data())


class RequiredJointEngineeringTests(unittest.TestCase):
    def config(self, pieces, *points, count=1, piles=(), ft="Steel", tt="Steel"):
        return support.SupportConfig("S1", sum(length for _, length in pieces)+80, list(piles), [],
            jack_count=count, target_jack_regions=(1,)*count, from_waler_type=ft, to_waler_type=tt,
            required_joints=settings(*points))

    def test_steel_jack_shim_and_exterior_boundaries_are_distinguished(self):
        pieces = [("steel",4000),("jack",600),("shim",150),("steel",5000)]
        for position, code in [(4000,None),(4600,"invalid_required_joint_kind"),(4750,None),(9750,"missing_required_joint")]:
            cfg=self.config(pieces,(position,"any"))
            result=evaluate_required_joints(cfg.required_joints,pieces,[],cfg.total_length)
            self.assertEqual([item.code for item in result.joint_issues], [] if code is None else [code])
        cfg=self.config(pieces,(4751,"any"))
        self.assertEqual(evaluate_required_joints(cfg.required_joints,pieces,[],cfg.total_length).joint_issues[0].code,"missing_required_joint")
        with self.assertRaises(ValueError):
            evaluate_required_joints(cfg.required_joints,[("steel",4000.0),("jack",600)],[],cfg.total_length)

    def test_whole_jack_side_equality_and_nonadjacent_steel(self):
        pieces=[("steel",5000),("jack",600),("steel",1000),("steel",4000)]
        for position,side,valid in [(5000,"outside",True),(5600,"inside",True),(6600,"inside",True),
                                    (5000,"inside",False),(5300,"inside",False),(5300,"outside",False)]:
            cfg=self.config(pieces,(position,side))
            facts=evaluate_required_joints(cfg.required_joints,pieces,[],cfg.total_length)
            self.assertEqual(not facts.side_issues,valid)
        cfg=self.config(pieces,(5000,"outside"),(6600,"inside"))
        self.assertTrue(support.evaluate_single_support(cfg,pieces).valid)

    def test_other_region_and_no_actual_jack_do_not_create_side_issue(self):
        pieces=[("steel",2000),("jack",600),("steel",4000),("steel",4000)]
        cfg=self.config(pieces,(6600,"outside"),piles=[5000])
        result=evaluate_required_joints(cfg.required_joints,pieces,[5000],cfg.total_length)
        self.assertFalse(result.side_issues)
        self.assertEqual(result.facts[0]["status"],"not_applicable")
        self.assertTrue(support.evaluate_single_support(cfg,pieces).valid)

    def test_both_actual_jacks_and_all_points_are_checked(self):
        pieces=[("steel",4000),("jack",600),("steel",2000),("jack",600),("steel",4000)]
        cfg=self.config(pieces,(6600,"inside"),count=2)
        result=evaluate_required_joints(cfg.required_joints,pieces,[],cfg.total_length)
        self.assertEqual([f["status"] for f in result.facts],["pass","fail"])
        self.assertEqual(result.side_issues[0].facts["piece_index"],3)
        cfg=self.config(pieces,(5000,"outside"),(6600,"inside"),count=2)
        result=evaluate_required_joints(cfg.required_joints,pieces,[],cfg.total_length)
        self.assertEqual(len(result.side_issues),2)

    def test_new_issues_preserve_reason_gates_and_generic_penalty_once(self):
        pieces=[("steel",5000),("jack",600),("steel",5000)]
        base=support.evaluate_single_support(self.config(pieces),pieces)
        invalid=support.evaluate_single_support(self.config(pieces,(4500,"any"),(10000,"any")),pieces)
        self.assertEqual(len(invalid.validation_issues),2)
        self.assertEqual(invalid.score-base.score,support.SUPPORT_INVALID_BASE_PENALTY)
        self.assertEqual({k:v for k,v in invalid.breakdown.items() if k!="invalid_penalty"},
                         {k:v for k,v in base.breakdown.items() if k!="invalid_penalty"})
        pieces=[("steel",4000),("jack",600),("shim",100),("shim",150),("steel",5000)]
        base=support.evaluate_single_support(self.config(pieces),pieces)
        invalid=support.evaluate_single_support(self.config(pieces,(4500,"any")),pieces)
        self.assertFalse(base.valid)
        self.assertEqual(base.breakdown,invalid.breakdown)
        self.assertEqual(base.score,invalid.score)
        self.assertEqual(invalid.validation_issues[-1].code,"missing_required_joint")

    def test_nonzero_gap_rc_terminal_is_material_station(self):
        pieces=[("steel",5000),("jack",600),("steel",5000),("shim",100)]
        cfg=self.config(pieces,(10600,"any"),tt="RC")
        self.assertTrue(support.evaluate_single_support(cfg,pieces).valid)
        cfg=self.config(pieces,(10680,"any"),tt="RC")
        self.assertEqual(support.evaluate_single_support(cfg,pieces).validation_issues[-1].code,"missing_required_joint")

    def test_preflight_proves_arithmetic_with_current_sizes_and_side_bounds(self):
        for position,side,allowed in [(4780,"any",False),(4750,"any",True),(4500,"inside",False),(4500,"outside",True)]:
            cfg=support.SupportConfig("S1",12000,[],[],target_jack_regions=(1,),required_joints=settings((position,side)))
            self.assertEqual(not support.preflight_required_joints(cfg),allowed)
        cfg=support.SupportConfig("S1",12000,[],[],target_jack_regions=(1,),steel_lengths=[4180,5000],required_joints=settings((4780,"any")))
        self.assertFalse(support.preflight_required_joints(cfg))

    def test_unconditional_column_boundary_is_not_rc_exempt(self):
        cfg=support.SupportConfig("S1",12000,[3170],[],target_jack_regions=(1,),required_joints=settings((4000,"any")))
        self.assertEqual(support.preflight_required_joints(cfg)[0].code,"REQUIRED_JOINT_FORBIDDEN")

    def test_preflight_cancellation_is_not_an_unreachable_verdict(self):
        token=Mock()
        token.raise_if_cancelled.side_effect=RuntimeError("cancelled")
        cfg=support.SupportConfig("S1",12000,[],[],target_jack_regions=(1,),required_joints=settings((4750,"any")))
        with self.assertRaisesRegex(RuntimeError,"cancelled"):
            support.preflight_required_joints(cfg,token)

    def test_early_gates_keep_complete_joint_and_side_facts_and_original_scores(self):
        from dataclasses import replace
        cases=[([("steel",4000),("steel",5000)],1,"invalid_jack_count"),
               ([("steel",4000),("jack",550),("steel",5000)],1,"invalid_jack_length"),
               ([("steel",4000),("jack",600),("shim",100),("shim",150),("steel",5000)],1,"invalid_shim_count"),
               ([("steel",4000),("jack",600),("shim",125),("steel",5000)],1,"invalid_shim_length")]
        for pieces,count,gate in cases:
            cfg=support.SupportConfig("S1",12000,[],[],jack_count=count,target_jack_regions=(1,)*count,
                required_joints=settings((10000,"any"),(4500,"outside"),(4600,"any")))
            layout=support.validate_support_layout(cfg,pieces)
            self.assertEqual([issue.code for issue in layout.reason_issues],[gate])
            joint_issues=[issue for issue in layout.issues if issue.code in ("missing_required_joint","invalid_required_joint_kind")]
            self.assertEqual([issue.facts["required_position"] for issue in joint_issues],[4500,4600,10000])
            plan=support.evaluate_single_support(cfg,pieces)
            base=support.evaluate_single_support(replace(cfg,required_joints=EMPTY_REQUIRED_JOINTS),pieces)
            self.assertEqual((plan.score,plan.breakdown),(base.score,base.breakdown))
            if gate=="invalid_jack_count":
                self.assertEqual(dict(layout.check_statuses)["required_joint_jack_side"],"not_applicable")
            else:
                self.assertEqual(layout.issues[-1].code,"invalid_required_joint_jack_side")


class RequiredJointSearchTests(unittest.TestCase):
    def test_conditions_are_used_before_top_n_and_two_points_form_an_interval(self):
        cfg=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000])
        with contextlib.redirect_stdout(io.StringIO()):
            unconstrained=support.generate_single_support_candidates(cfg,final_candidate_count=1)
            cfg.required_joints=settings((5000,"outside"),(6600,"inside"))
            diag={}
            constrained=support.generate_single_support_candidates(cfg,final_candidate_count=1,diagnostics_out=diag)
        self.assertFalse(any(6600 in plan.joints for plan in unconstrained))
        self.assertTrue(constrained)
        plan=constrained[0]
        self.assertTrue(plan.valid)
        self.assertIn(5000,plan.joints)
        self.assertIn(6600,plan.joints)
        position=sum(length for _,length in plan.pieces[:plan.jack_placements[0].piece_index])
        self.assertGreaterEqual(position,5000)
        self.assertLessEqual(position+600,6600)
        self.assertLessEqual(diag["diagnostics"]["peak_retained_states_per_sum"],support.SUPPORT_DP_MAX_STATES_PER_SUM)

    def test_three_points_and_dual_jacks_against_independent_small_oracle(self):
        import itertools
        pieces=[("steel",5000),("jack",600),("steel",2000),("jack",600),("steel",4000)]
        cfg=support.SupportConfig("S1",12280,[],[],jack_count=2,target_jack_regions=(1,1),steel_lengths=[2000,4000,5000],
                                  required_joints=settings((5000,"outside"),(7600,"any"),(8200,"inside")))
        oracle=[]
        base=copy.copy(cfg)
        base.required_joints=EMPTY_REQUIRED_JOINTS
        for candidate in set(itertools.permutations(pieces)):
            cumulative=0
            boundaries={}
            ranges=[]
            for index,(kind,length) in enumerate(candidate):
                if index:
                    boundaries[cumulative]=(candidate[index-1][0],kind)
                if kind=="jack":
                    ranges.append((cumulative,cumulative+length))
                cumulative+=length
            if all(r in boundaries and "steel" in boundaries[r] for r in (5000,7600,8200)) and all(a>=5000 and b<=8200 for a,b in ranges):
                if support.evaluate_single_support(base,list(candidate)).valid:
                    oracle.append(candidate)
        self.assertTrue(oracle)
        with contextlib.redirect_stdout(io.StringIO()):
            plans=support.generate_single_support_candidates(cfg)
        self.assertTrue(plans)
        self.assertTrue(any(tuple(plan.pieces) in oracle for plan in plans))
        self.assertTrue(all(plan.valid for plan in plans))

    def test_prefix_identity_keeps_order_modes_context_and_remaining_resources(self):
        from bracing_optimizer.algorithms.required_support_search import PrefixState
        a=PrefixState(("context",),(("steel",5000),("jack",600),("steel",6000)),"none",0)
        b=PrefixState(("context",),(("steel",6000),("jack",600),("steel",5000)),"none",0)
        self.assertEqual(a.station,b.station)
        self.assertNotEqual(a,b)
        from dataclasses import replace
        for changed in (replace(a,mode="to",shim=100),replace(a,context=("other",)),replace(a,remaining=(2000,)),replace(a,pending_jack=True)):
            self.assertNotEqual(a,changed)

    def test_shared_contexts_respect_partner_beam_gap_and_side(self):
        from dataclasses import replace
        first=support.SupportConfig("A",10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000],
                                    required_joints=settings((5000,"outside")))
        second=replace(first,support_id="B",total_length=10684,required_joints=settings((6600,"inside")))
        first.required_joint_contexts=(replace(first,required_joint_contexts=()),second)
        with contextlib.redirect_stdout(io.StringIO()):
            plans=support.generate_single_support_candidates(first)
        self.assertTrue(plans)
        for plan in plans:
            partner=support.evaluate_single_support(second,plan.pieces)
            self.assertTrue(partner.valid)
            self.assertEqual(partner.gap,plan.gap+4)
        second.waler_centers=[6600]
        self.assertFalse(support.generate_single_support_candidates(first))

    def test_side_and_partner_context_are_in_cache_identity(self):
        from dataclasses import replace
        cfg=support.SupportConfig("A",12000,[],[],target_jack_regions=(1,),required_joints=settings((5000,"any")))
        original=support.get_support_config_key(cfg)
        self.assertNotEqual(original,support.get_support_config_key(replace(cfg,required_joints=settings((5000,"outside")))))
        partner=replace(cfg,support_id="B")
        cfg.required_joint_contexts=(replace(cfg,required_joint_contexts=()),partner)
        first=support.get_support_config_key(cfg)
        partner.total_length+=4
        self.assertNotEqual(first,support.get_support_config_key(cfg))

    def test_actual_phase1_cache_key_includes_side_columns_partner_and_slot_equivalence(self):
        from dataclasses import replace
        def key(cfg):
            return support.build_support_candidate_cache_key(cfg,max_length_combinations=100,final_candidate_count=100,beam_width=50,max_layouts_per_combo=20)
        cfg=support.SupportConfig("A",12000,[],[],target_jack_regions=(1,),required_joints=settings((5000,"any")))
        original=key(cfg)
        self.assertNotEqual(original,key(replace(cfg,required_joints=settings((5000,"outside")))))
        self.assertNotEqual(original,key(replace(cfg,pile_centers=[3000])))
        self.assertEqual(original,key(replace(cfg,required_joints=settings((None,"any"),(None,"any"),(5000,"any")))))
        partner=replace(cfg,support_id="B")
        shared=replace(cfg,required_joint_contexts=(cfg,partner))
        baseline=key(shared)
        for changed in (replace(partner,total_length=12004),replace(partner,waler_centers=[6500]),
                        replace(partner,required_joints=settings((5000,"outside")))):
            self.assertNotEqual(baseline,key(replace(shared,required_joint_contexts=(cfg,changed))))
        self.assertNotEqual(original,key(replace(cfg,required_joints=EMPTY_REQUIRED_JOINTS)))

    def test_phase1_is_deterministic_and_does_not_claim_complete_search(self):
        cfg=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000],required_joints=settings((6600,"any")))
        records=[]
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(2):
                diag={}
                plans=support.generate_single_support_candidates(cfg,diagnostics_out=diag)
                records.append([asdict(plan) for plan in plans])
                self.assertEqual(diag["diagnostics"]["prefix_bucket_semantics"],"full_piece_sum")
        self.assertEqual(*records)

    def test_cancelled_search_does_not_publish_candidate_record(self):
        cfg=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000],required_joints=settings((6600,"any")))
        token=Mock()
        token.raise_if_cancelled.side_effect=[None]*8+[RuntimeError("cancelled")]
        output={}
        with self.assertRaisesRegex(RuntimeError,"cancelled"):
            support.generate_single_support_candidates(cfg,diagnostics_out=output,cancellation_token=token)
        self.assertEqual(output,{})

    def test_shared_members_can_require_six_positions_without_truncation(self):
        from dataclasses import replace
        first=support.SupportConfig("A",12680,[],[],target_jack_regions=(1,),steel_lengths=[2000],
            required_joints=settings((2000,"any"),(6000,"outside"),(8600,"inside")))
        second=replace(first,support_id="B",total_length=12684,
            required_joints=settings((4000,"any"),(6600,"inside"),(10600,"any")))
        compiled=replace(first,required_joint_contexts=(first,second))
        with contextlib.redirect_stdout(io.StringIO()):
            plans=support.generate_single_support_candidates(compiled)
        self.assertTrue(plans)
        self.assertTrue(all({2000,4000,6000,6600,8600,10600}.issubset(plan.joints) for plan in plans))
        self.assertEqual(len(first.required_joints),3)
        self.assertEqual(len(second.required_joints),3)

    def test_both_dp_and_beam_have_cancellation_checkpoints(self):
        from collections import Counter
        from bracing_optimizer.algorithms.required_support_search import discover_combinations,fixed_combo_beam
        cfg=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000],required_joints=settings((6600,"any")))
        token=Mock()
        token.raise_if_cancelled.side_effect=[None,RuntimeError("cancelled")]
        with self.assertRaisesRegex(RuntimeError,"cancelled"):
            discover_combinations(cfg,Counter(),token)
        combo={"steel_lengths":[1000,4000,5000],"shim":0,"gap":80,
               "witness":(("steel",5000),("jack",600),("steel",1000),("steel",4000))}
        token=Mock()
        token.raise_if_cancelled.side_effect=[None,RuntimeError("cancelled")]
        with self.assertRaisesRegex(RuntimeError,"cancelled"):
            fixed_combo_beam(cfg,combo,50,Counter(),token)

    def test_shared_opposite_sides_do_not_release_the_shared_invariant(self):
        from dataclasses import replace
        first=support.SupportConfig("A",10080,[],[],target_jack_regions=(1,),steel_lengths=[4400,5000],
            shared_layout_group="G1",required_joints=settings((5000,"inside")))
        second=replace(first,support_id="B",required_joints=settings((5000,"outside")))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(support.generate_single_support_candidates(first))
            self.assertTrue(support.generate_single_support_candidates(second))
            self.assertFalse(support.generate_single_support_candidates(replace(first,required_joint_contexts=(first,second))))
        self.assertEqual(first.shared_layout_group,"G1")
        self.assertEqual(second.required_joints[0].jack_side,"outside")

    def test_rc_terminal_witness_survives_same_beam_capacity(self):
        cfg=support.SupportConfig("S1",9780,[],[],target_jack_regions=(1,),steel_lengths=[4000,5000],
            from_waler_type="RC",to_waler_type="RC",required_joints=settings((100,"any")))
        with contextlib.redirect_stdout(io.StringIO()):
            plans=support.generate_single_support_candidates(cfg,beam_width=1)
        self.assertTrue(plans)
        self.assertEqual(plans[0].pieces[0],("shim",100))
        self.assertIn(100,plans[0].joints)


class RequiredJointOperationTests(unittest.TestCase):
    @staticmethod
    def request(configs):
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZoneRequest
        from bracing_optimizer.application.solver_input_builder import SupportZoneInput,SupportOptimizationUnit,SupportAdjacencyContract
        from bracing_optimizer.domain.material_rules import MaterialRatioTargets
        from tests.support_comparison_fixtures import zone_from_configs
        zone=zone_from_configs(configs)
        return OptimizeSupportZoneRequest(zone,MaterialRatioTargets.normalized(50,50,0),10000)

    def test_unreachable_point_stops_before_cache_lookup_and_generation(self):
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
        from unittest.mock import patch
        cfg=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),required_joints=settings((4780,"any")))
        cache={"existing":"preserved"}
        with patch.object(support,"generate_single_support_candidates") as generate,patch.object(support,"build_support_candidate_cache_key") as key,patch.object(support,"build_global_solution") as phase2:
            result=OptimizeSupportZone(cache).execute(self.request([cfg]))
        self.assertIsNone(result.solution)
        self.assertFalse(result.diagnostics.phase2_executed)
        self.assertEqual(result.diagnostics.search_stage,"PREFLIGHT")
        self.assertIn("4780",result.diagnostics.main_issue_message)
        self.assertEqual(result.candidate_cache_updates,{})
        self.assertEqual(cache,{"existing":"preserved"})
        generate.assert_not_called();key.assert_not_called();phase2.assert_not_called()

    def test_direction_conflict_precedes_arithmetic_and_keeps_all_slot_targets(self):
        from unittest.mock import patch
        cfg = support.SupportConfig("S5", 21300, [7700, 13600], [], jack_count=2,
            target_jack_regions=(2, 2), required_joints=settings((2000, "inside")))
        with patch.object(support, "configured_steel_lengths", side_effect=AssertionError("arithmetic")):
            issue, = support.preflight_required_joints(cfg)
        self.assertEqual(issue.code, support.REQUIRED_JOINT_SIDE_TARGET_CONFLICT)
        self.assertEqual(issue.facts["existing_targets"], ((0, 2), (1, 2)))
        self.assertNotIn("target_index", issue.facts)
        self.assertIn("目標第 2、2 區皆位於斷點後方", issue.message)

    def test_direct_zone_direction_preflight_blocks_warm_cache_and_shared_partner(self):
        from dataclasses import replace
        from unittest.mock import patch
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
        for shared in (False, True):
            with self.subTest(shared=shared):
                bad = support.SupportConfig("B", 21300, [7700, 13600], [],
                    target_jack_regions=(2,), shared_layout_group="G" if shared else "",
                    required_joints=settings((None, "any"), (None, "any"), (5000, "inside")))
                configs = [replace(bad, support_id="A", required_joints=EMPTY_REQUIRED_JOINTS), bad] if shared else [bad]
                request = self.request(configs)
                before = copy.deepcopy(request)
                cache = {"warm": ["preserve"]}
                with patch("bracing_optimizer.application.optimize_support_zone.load_support_candidate_pool") as pool, \
                        patch.object(support, "generate_single_support_candidates") as generate, \
                        patch.object(support, "build_global_solution") as phase2:
                    result = OptimizeSupportZone(cache).execute(request)
                self.assertIsNone(result.solution)
                self.assertEqual(result.diagnostics.search_status, "validation_failed")
                self.assertEqual(result.diagnostics.search_stage, "PREFLIGHT")
                self.assertFalse(result.diagnostics.phase2_executed)
                self.assertEqual(result.diagnostics.affected_component_ids, ["B"])
                self.assertIn("B：斷點 3", result.diagnostics.main_issue_message)
                self.assertEqual(result.candidate_cache_updates, {})
                self.assertEqual(cache, {"warm": ["preserve"]})
                self.assertEqual(request, before)
                pool.assert_not_called(); generate.assert_not_called(); phase2.assert_not_called()

    def test_preflight_displays_warning_without_claiming_global_search_ran(self):
        from bracing_optimizer.presentation.dialogs.support_solver_dialog import SupportSolverDialog
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
        from unittest.mock import patch
        cfg=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),required_joints=settings((4780,"any")))
        diagnostics=OptimizeSupportZone({}).execute(self.request([cfg])).diagnostics
        dialog=object.__new__(SupportSolverDialog)
        dialog.summary_var=Mock();dialog.dialog=Mock()
        with patch("bracing_optimizer.presentation.dialogs.support_solver_dialog.messagebox.showwarning") as warning:
            dialog._display_diagnostics_only(diagnostics)
        warning.assert_called_once()
        self.assertIn("4780",warning.call_args.args[1])
        self.assertIn("600 mm",warning.call_args.args[1])
        self.assertIn("100, 150, 200, 300",warning.call_args.args[1])
        self.assertIn("未執行候選或全域搜尋",dialog.summary_var.set.call_args.args[0])
        self.assertNotIn("已使用最大搜尋強度",dialog.summary_var.set.call_args.args[0])

    def test_candidate_and_phase2_failure_discard_all_staged_cache_updates(self):
        from dataclasses import replace
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone
        from unittest.mock import patch
        first=support.SupportConfig("S1",10680,[],[],target_jack_regions=(1,),steel_lengths=[1000,4000,5000],required_joints=settings((6600,"any")))
        second=replace(first,support_id="S2")
        pieces=[("steel",5000),("jack",600),("steel",1000),("steel",4000)]
        plans=[support.evaluate_single_support(c,pieces) for c in (first,second)]
        for failure in ("candidate","phase2"):
            cache={"existing":"preserved"}
            invalid=make_declared_solution(plans)
            invalid.valid=False
            invalid.reason="spacing failure"
            generated=[[plans[0]],[] if failure=="candidate" else [plans[1]]]
            with patch.object(support,"generate_single_support_candidates",side_effect=generated),patch.object(support,"build_global_solution",return_value=invalid):
                result=OptimizeSupportZone(cache).execute(self.request([first,second]))
            self.assertIsNone(result.solution)
            self.assertEqual(result.candidate_cache_updates,{})
            self.assertEqual(cache,{"existing":"preserved"})
            self.assertFalse(result.diagnostics.infeasibility_proven)
            if failure=="candidate":
                self.assertIn("本輪未找到",result.diagnostics.main_issue_message)

    def test_shared_end_to_end_cache_slot_reorder_manual_and_save_load(self):
        from tests.test_solver_input_builder import SupportInputBuilderTests
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone,OptimizeSupportZoneRequest
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.domain.material_rules import MaterialRatioTargets
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
        rows=[{"StrutID":"A","StartX":0,"StartY":900,"EndX":10680,"EndY":900,"SharedLayoutGroup":"G1","TargetJackRegions":[1]},
              {"StrutID":"B","StartX":0,"StartY":1100,"EndX":10684,"EndY":1100,"SharedLayoutGroup":"G1","TargetJackRegions":[1]}]
        model=SupportInputBuilderTests._geometry_model(rows)
        model.struts[0]=stage_support_required_joints(model.struts[0],[
            {"position":5000,"jack_side":"outside"},{"position":None,"jack_side":"any"},{"position":None,"jack_side":"any"}])
        model.struts[1]=stage_support_required_joints(model.struts[1],[
            {"position":5600,"jack_side":"any"},{"position":None,"jack_side":"any"},{"position":None,"jack_side":"any"}])
        builder=SupportInputBuilder()
        def request():
            return OptimizeSupportZoneRequest(builder.build_zone(model,"Z1"),MaterialRatioTargets.normalized(50,50,0),10000)
        cache={};use_case=OptimizeSupportZone(cache)
        result=use_case.execute(request())
        self.assertIsNotNone(result.solution)
        self.assertTrue(result.solution.valid)
        self.assertEqual([plan.gap for plan in result.solution.plans],[80,84])
        self.assertEqual(result.solution.plans[0].pieces,result.solution.plans[1].pieces)
        use_case.adopt_candidate_cache_updates(result)
        slots=model.struts[0]["RequiredJoints"]
        slots[0],slots[2]=slots[2],slots[0]
        from unittest.mock import patch
        with patch.object(support,"generate_single_support_candidates",side_effect=AssertionError("equivalent slots should reuse cache")):
            cached=use_case.execute(request())
        self.assertEqual([asdict(plan) for plan in cached.solution.plans],[asdict(plan) for plan in result.solution.plans])
        self.assertEqual(cached.candidate_cache_updates,{})
        # Rebinding uses current UI slots; it never alters the committed cache snapshot.
        from bracing_optimizer.algorithms.required_support_search import refresh_required_diagnostics
        record=copy.deepcopy(next(iter(cache.values()))["diagnostics"])
        cfg=request().input.configs[0]
        refresh_required_diagnostics(cfg,record)
        own=next(item for item in record["diagnostics"]["required_joint_contexts"] if item["support_id"]=="A")
        self.assertEqual(own["settings"][0]["slot_index"],2)
        editing=SupportPlanEditing(model,builder)
        staged=editing.stage_edit(cached.solution,"A",[("steel",4000),("jack",600),("steel",6000)])
        self.assertTrue(staged.changed)
        self.assertFalse(staged.plan.valid)
        self.assertFalse(staged.complete_assessment)
        self.assertTrue(all(not plan.valid for plan in staged.solution.plans))
        results=ProjectResultModel(result_items={"Z1":{"type":"support","result":staged.solution,"visible":True}}).to_payload([])
        data={"schema_version":4,"project_information":{},"input_data":model.to_case_data(),
              "dxf_asset":None,"dxf_import_state":None,"result":results}
        ProjectSerializer.validate_for_load(json.loads(json.dumps(data)))
        restored=ProjectResultModel.from_payload(results)
        self.assertEqual(restored.to_payload([]),results)


class RequiredJointManualTests(unittest.TestCase):
    def model(self):
        return same_plane_project(struts=[{"StrutID":"S1","StartX":0,"StartY":0,"EndX":10680,"EndY":0,
            "Zoning":"Z1","TargetJackRegions":[1],"RequiredJoints":[
                {"position":5000,"jack_side":"any"},{"position":None,"jack_side":"any"},{"position":None,"jack_side":"any"}]}])

    def test_side_only_changes_are_stale_and_manual_invalid_still_stages(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        model=self.model()
        editing=SupportPlanEditing(model,SupportInputBuilder())
        cfg=editing.config_by_id("S1")
        pieces=[("steel",5000),("jack",600),("steel",5000)]
        solution=make_declared_solution([support.evaluate_single_support(cfg,pieces)])
        baseline=editing.semantic_baseline(solution,"S1")
        model.struts[0]["RequiredJoints"][0]["jack_side"]="inside"
        self.assertFalse(editing.semantic_baseline_matches(solution,baseline))
        staged=editing.stage_edit(solution,"S1",[("steel",5000),("jack",600),("steel",1000),("steel",4000)])
        self.assertTrue(staged.changed)
        self.assertFalse(staged.plan.valid)
        self.assertEqual(staged.plan.validation_issues[-1].code,"invalid_required_joint_jack_side")
        self.assertTrue(solution.plans[0].valid)

    def test_shared_partner_is_in_baseline_but_unrelated_member_is_not(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        model=self.model()
        partner=copy.deepcopy(model.struts[0]);partner["StrutID"]="S2"
        unrelated=copy.deepcopy(partner);unrelated["StrutID"]="S3"
        model.struts.extend([partner,unrelated])
        from tests.elevation_fixtures import set_test_elevations
        set_test_elevations(model)
        for index,row in enumerate(model.struts):
            row.update(StartY=index*1000,EndY=index*1000)
        for row in model.struts[:2]:
            row["SharedLayoutGroup"]="G1"
        editing=SupportPlanEditing(model,SupportInputBuilder())
        pieces=[("steel",5000),("jack",600),("steel",5000)]
        solution=make_declared_solution([support.evaluate_single_support(editing.config_by_id(row["StrutID"]),pieces) for row in model.struts])
        baseline=editing.semantic_baseline(solution,"S1")
        model.struts[2]["RequiredJoints"][0]["jack_side"]="outside"
        self.assertTrue(editing.semantic_baseline_matches(solution,baseline))
        model.struts[1]["RequiredJoints"][0]["jack_side"]="outside"
        self.assertFalse(editing.semantic_baseline_matches(solution,baseline))

    def test_manual_side_uses_actual_region_and_does_not_enforce_target_filter(self):
        model=self.model()
        model.struts[0].update(ColumnPositions="5000",TargetJackRegions=[2])
        model.struts[0]["RequiredJoints"][0]={"position":6600,"jack_side":"outside"}
        cfg=SupportInputBuilder().build_one(model,"S1")
        plan=support.evaluate_single_support(cfg,[("steel",2000),("jack",600),("steel",4000),("steel",4000)])
        self.assertTrue(plan.valid)
        self.assertFalse(support.plan_matches_jack_targets(cfg,plan))
        self.assertFalse(any(issue.code=="invalid_required_joint_jack_side" for issue in plan.validation_issues))

    def test_project_manual_gate_rejects_setting_without_rejudging_saved_layout(self):
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from tests.test_project_validation_rules import direction_project
        model = direction_project()
        cfg = support.SupportConfig("S5", 21300, [7700, 13600], [],
            target_jack_regions=(2,), required_joints=settings((5000, "inside")))
        plan = support.evaluate_single_support(cfg, [
            ("steel", 5000), ("steel", 6500), ("shim", 100), ("jack", 600), ("steel", 9000)])
        self.assertTrue(plan.valid)
        self.assertEqual(dict(support.validate_support_layout(cfg, plan.pieces).check_statuses)
                         ["required_joint_jack_side"], "not_applicable")
        before = copy.deepcopy((model.__dict__, asdict(plan)))
        with self.assertRaisesRegex(ValueError, "S5.*5000 mm"):
            SupportPlanEditing(model, SupportInputBuilder()).config_by_id("S5")
        self.assertEqual((model.__dict__, asdict(plan)), before)


class RequiredJointPersistenceTests(unittest.TestCase):
    def payload(self, *, include_result=False):
        from bracing_optimizer.application.project_results import ProjectResultModel
        model=RequiredJointManualTests().model()
        model.struts[0]["RequiredJoints"][0]["jack_side"]="inside"
        result=None
        if include_result:
            cfg=SupportInputBuilder().build_one(model,"S1")
            plan=support.evaluate_single_support(cfg,[("steel",5000),("jack",600),("steel",5000)])
            solution=make_declared_solution([plan])
            result=ProjectResultModel(result_items={"Z1":{"type":"support","result":solution,"visible":True}}).to_payload([])
        return {"schema_version":4,"project_information":{},"input_data":model.to_case_data(),"dxf_asset":None,"dxf_import_state":None,"result":result}

    def test_storage_requires_three_exact_records_and_never_repairs_them(self):
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer,ProjectPersistenceError
        values=[None,[],[4500,6000],empty_required_joint_data()[:2],empty_required_joint_data()+empty_required_joint_data()[:1]]
        for field,value in (("position",True),("position",4500.0),("position",0),("jack_side","unknown")):
            bad=empty_required_joint_data();bad[0]={"position":4500,"jack_side":"any"};bad[0][field]=value;values.append(bad)
        bad=empty_required_joint_data();bad[0]["jack_side"]="inside";values.append(bad)
        bad=empty_required_joint_data();bad[0]["position"]=bad[1]["position"]=5000;values.append(bad)
        bad=empty_required_joint_data();bad[0].pop("jack_side");values.append(bad)
        bad=empty_required_joint_data();bad[0]["region"]=1;values.append(bad)
        for value in values:
            data=self.payload();data["input_data"]["struts"][0]["RequiredJoints"]=value
            before=copy.deepcopy(data)
            with self.subTest(value=value),self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(data)
            self.assertEqual(data,before)
        data=self.payload();data["input_data"]["struts"][0].pop("RequiredJoints")
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate_for_load(data)

    def test_invalid_side_result_round_trip_preserves_verdict_and_never_evaluates(self):
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
        from unittest.mock import patch
        data=self.payload(include_result=True)
        encoded=json.loads(json.dumps(data))
        with patch.object(support,"evaluate_single_support",side_effect=AssertionError("load must not evaluate")),patch.object(support,"validate_support_layout",side_effect=AssertionError("load must not validate engineering")):
            ProjectSerializer.validate_for_load(encoded)
            restored=ProjectResultModel.from_payload(encoded["result"])
        plan=restored.result_items["Z1"]["result"].plans[0]
        self.assertFalse(plan.valid)
        self.assertEqual(plan.validation_issues[-1].code,"invalid_required_joint_jack_side")
        self.assertEqual(restored.to_payload([]),data["result"])

    def test_direction_conflict_can_save_and_open_with_historical_result_unchanged(self):
        import tempfile
        from unittest.mock import patch
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.application.project_service import (
            ProjectService, BuildProjectPayloadRequest, SaveProjectRequest)
        from bracing_optimizer.application.project_validation import ProjectDataValidator
        from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus
        from tests.test_project_validation_rules import direction_project
        model = direction_project()
        cfg = support.SupportConfig("S5", 21300, [7700, 13600], [],
            target_jack_regions=(2,), required_joints=settings((5000, "inside")))
        plan = support.evaluate_single_support(cfg, [
            ("steel", 5000), ("steel", 6500), ("shim", 100), ("jack", 600), ("steel", 9000)])
        results = ProjectResultModel(result_items={"Z1": {
            "type": "support", "result": make_declared_solution([plan]), "visible": True,
            "support_plan_origins": {"S5": "automatic"}}})
        before = copy.deepcopy((model.to_case_data(), results.to_payload([])))
        service = ProjectService()
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(support, "evaluate_single_support", side_effect=AssertionError("no reevaluation")), \
                patch.object(support, "preflight_required_joints", side_effect=AssertionError("no preflight")):
            payload = service.build_project_payload(BuildProjectPayloadRequest(
                "direction-case", model, results, DxfWorkflowStatus.NONE, None, None))
            path = Path(directory) / "project.json"
            service.save_project(SaveProjectRequest(path, payload, None, None, None, None, True))
            restored = service.load_project(path).hydrated_project
        self.assertEqual((model.to_case_data(), results.to_payload([])), before)
        self.assertEqual(restored.project_data.to_case_data(), before[0])
        record = next(iter(restored.project_results.plan_records.values()))
        self.assertEqual(record.member_id, 'S5')
        self.assertEqual(record.pieces, tuple(plan.pieces))
        self.assertEqual(record.calculation['score'], plan.score)
        self.assertEqual(restored.project_results.current_validation['plans'][record.plan_id]['state'], 'pending')
        report = ProjectDataValidator().validate(restored.project_data)
        self.assertFalse(report.valid)
        self.assertIn("S5", report.errors[0].message)

    def test_malformed_issue_source_slot_region_and_endpoints_are_rejected(self):
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer,ProjectPersistenceError
        for field,value in (("slot_index",True),("slot_index",2),("side","outside"),("required_position",5001),
                            ("actual_region",2),("cut_region",2),("end",5601)):
            data=self.payload(include_result=True)
            issue=data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]["validation_issues"][-1]
            issue["facts"][field]=value
            with self.subTest(field=field),self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(data)

    def test_slot_order_empty_identity_and_arithmetic_unreachable_values_round_trip(self):
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
        data=self.payload()
        values=[{"position":10000,"jack_side":"outside"},{"position":None,"jack_side":"any"},{"position":4780,"jack_side":"any"}]
        data["input_data"]["struts"][0]["RequiredJoints"]=values
        ProjectSerializer.validate_for_load(data)
        restored=ProjectDataModel.from_case_data(json.loads(json.dumps(data))["input_data"])
        self.assertEqual(restored.struts[0]["RequiredJoints"],values)

    def test_missing_and_wrong_kind_issues_keep_position_order_on_round_trip(self):
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer,ProjectPersistenceError
        model=RequiredJointManualTests().model()
        model.struts[0]["RequiredJoints"]=[{"position":5000,"jack_side":"any"},
            {"position":4600,"jack_side":"any"},{"position":10000,"jack_side":"any"}]
        cfg=SupportInputBuilder().build_one(model,"S1")
        plan=support.evaluate_single_support(cfg,[("steel",4000),("jack",600),("shim",150),("steel",5000)])
        new_issues=[item for item in plan.validation_issues if item.code.startswith(("missing_required","invalid_required"))]
        self.assertEqual([item.facts["required_position"] for item in new_issues],[4600,5000,10000])
        self.assertEqual([item.code for item in new_issues],["invalid_required_joint_kind","missing_required_joint","missing_required_joint"])
        result=ProjectResultModel(result_items={"Z1":{"type":"support","result":make_declared_solution([plan]),"visible":True}}).to_payload([])
        data={"schema_version":4,"project_information":{},"input_data":model.to_case_data(),"dxf_asset":None,"dxf_import_state":None,"result":result}
        ProjectSerializer.validate_for_load(data)
        issue=data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]["validation_issues"][-3]
        issue["facts"]["right_piece_index"]=4
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate_for_load(data)
