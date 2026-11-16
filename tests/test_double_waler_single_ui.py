import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import Mock

from bracing_optimizer.algorithms.solver_search import SolverDiagnostics
from bracing_optimizer.application.optimize_waler_pair import OptimizeWalerPair, WalerPairSingleAdapter
from bracing_optimizer.application.solver_operation_registry import SolverKind, SolverOperationRegistry
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from bracing_optimizer.presentation.dialogs.waler_solver_dialog import WalerSolverDialog
from tests.test_optimize_waler_pair import request


class DoubleWalerSingleUITests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.request = request(difference=5.)
        self.optimizer = OptimizeWalerPair()
        self.callback = Mock()
        self.registry = SolverOperationRegistry()
        self.handle = self.registry.register_snapshot(SolverKind.SINGLE_WALER)
        self.dialog = WalerSolverDialog(self.root, self.request.input.inputs[0], {}, self.callback,
            WalerPairSingleAdapter(self.request.input, self.optimizer), WalerSolverBusyGuard(),
            self.registry, self.handle, Mock())
        self.root.update()

    def candidate(self):
        candidate = self.optimizer.evaluate_order(self.request, (6000, 6000, 8000))
        return {**candidate.plans[0], "shared_layout_candidate": candidate.link,
                "shared_layout_plans": list(candidate.plans)}

    def test_single_view_names_both_members_and_applies_complete_two_plan_transport(self):
        def labels(widget):
            values = [str(widget.cget("text"))] if isinstance(widget, ttk.Label) else []
            return values + [value for child in widget.winfo_children() for value in labels(child)]
        self.assertTrue(any("W1／W2" in label for label in labels(self.dialog.dialog)))
        self.dialog._display_results([self.candidate()], diagnostics=SolverDiagnostics("waler", legal_solution_found=True))
        self.dialog.candidate_tree.selection_set("0")
        self.dialog._apply()
        self.callback.assert_called_once()
        plan = self.callback.call_args[0][0]["selected_plan"]
        self.assertEqual(len(plan["shared_layout_plans"]), 2)
        self.assertEqual([item["gap"] for item in plan["shared_layout_plans"]], [0, 5])

    def test_common_candidate_summary_shows_both_own_gaps(self):
        summary = self.dialog._format_plan_summary(1, self.candidate())
        self.assertIn("W1 Gap 0 mm", summary)
        self.assertIn("W2 Gap 5 mm", summary)
        self.dialog._on_close()


if __name__ == "__main__":
    unittest.main()
