"""Native Tk coverage for event bindings, item ordering and lifecycle cleanup."""
import copy
import time
import unittest
from unittest.mock import patch

from dxf_import.preview import RenderScheduler
from test_dxf_preview_pan import make_dialog


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


class NativePanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tkinter as tk
        cls.tk = tk
        try:
            cls.root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(str(exc))
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.errors=[]
        self.root.report_callback_exception=lambda *args:self.errors.append(args)
        d,_,_=make_dialog()
        self.d=d
        d.tk=self.tk
        d.window=self.tk.Toplevel(self.root)
        d.window.geometry('150x100+20+20')
        d.window.bind('<Destroy>',d._on_review_pan_destroy)
        d.preview_window=self.tk.Toplevel(d.window)
        d.preview_window.geometry('700x500+220+80')
        d.preview_window.bind('<FocusOut>',d._on_pan_focus_out)
        d.canvas=None
        del d._preview_canvas_is_displayable
        d.render_scheduler=RenderScheduler(d.window.after_idle,d._flush_render_updates,
            d.performance_diagnostics,after_delay=d.window.after,
            after_cancel=d._cancel_render_after,before_request=d._before_preview_render_request)
        d._create_preview_canvas(d.preview_window)
        d.preview_window.focus_force()  # Test setup; production never forces focus.
        self.pump()

    def tearDown(self):
        self.d.window.destroy()
        self.root.update()
        self.assertEqual(self.errors,[])

    def pump(self):
        self.root.update()
        deadline=time.monotonic()+2
        while self.d.render_scheduler.pending:
            self.assertLess(time.monotonic(),deadline,'pan scheduler did not settle')
            time.sleep(.002)
            self.root.update()
        self.assertEqual(self.errors,[])

    def native_scene(self):
        c=self.d.canvas
        return [(c.type(item),tuple(c.coords(item)),
                 tuple(sorted((key,value[-1]) for key,value in c.itemconfigure(item).items())))
                for item in c.find_all() if c.itemcget(item,'state')!='hidden']

    def assert_normal_scene(self):
        before=self.native_scene()
        hits=copy.deepcopy((self.d.canvas_member_hit_lines,self.d.canvas_candidate_hit_points,
                            self.d.canvas_error_source_hit_lines))
        self.d._rebuild_preview_scene()
        after=self.native_scene()
        self.assertEqual(len(before),len(after))
        for (kind,coords,options),(kind2,coords2,options2) in zip(before,after):
            self.assertEqual((kind,options),(kind2,options2))
            for a,b in zip(coords,coords2):self.assertAlmostEqual(a,b,delta=1e-6)
        actual=(self.d.canvas_member_hit_lines,self.d.canvas_candidate_hit_points,
                self.d.canvas_error_source_hit_lines)
        for records,other in zip(hits,actual):
            self.assertEqual(len(records),len(other))
            for record,expected in zip(records,other):
                self.assertEqual(record[0],expected[0])
                for point,point2 in zip(record[1:],expected[1:]):
                    for a,b in zip(point,point2):self.assertAlmostEqual(a,b,delta=1e-6)

    def test_real_bindings_coalesce_and_release_outside_canvas(self):
        d=self.d
        before=d.performance_diagnostics.full_scene_rebuilds
        movable=set(d.canvas.find_all())-set(d.canvas.find_withtag('coordinate_axis'))
        self.assertEqual(set(d.canvas.find_withtag('!coordinate_axis')),movable)
        d.canvas.event_generate('<ButtonPress-2>',x=200,y=200)
        scale=d.preview_viewport.scale
        for i in range(1,20): d.canvas.event_generate('<B2-Motion>',x=200+i,y=200+i,state=0x0200)
        target=d.preview_interaction.pan_to((730.,520.),(scale,scale),y_axis_screen_down=True)
        d.canvas.event_generate('<ButtonRelease-2>',x=730,y=520)
        self.pump()
        self.assertEqual(d.preview_view_bounds,target)
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before+1)
        self.assertFalse(d.preview_interaction.pan_active)
        self.assert_normal_scene()

    def test_native_fast_move_preserves_order_fixed_axis_and_all_hits(self):
        d=self.d
        before=d.performance_diagnostics.full_scene_rebuilds
        d.canvas.event_generate('<ButtonPress-2>',x=200,y=200)
        d.canvas.event_generate('<B2-Motion>',x=202,y=201,state=0x0200)
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds,before)
        self.assertTrue(d.canvas_error_source_hit_lines)
        self.assertTrue(d.canvas_candidate_hit_points)
        self.assert_normal_scene()
        d._end_canvas_pan()
        self.pump()

    def test_internal_and_external_focus_have_different_cleanup(self):
        d=self.d
        entry=self.tk.Entry(d.preview_window)
        entry.place(x=5,y=100)
        self.pump()
        d._start_canvas_pan(type('Event',(),dict(x=200,y=200))())
        d._drag_canvas_pan(type('Event',(),dict(x=203,y=201))())
        entry.focus_set()
        self.pump()
        self.assertTrue(d.preview_interaction.pan_active)
        d.window.focus_force()
        self.pump()
        self.assertFalse(d.preview_interaction.pan_active)
        self.assertEqual(d._preview_canvas_frame.cget('cursor'), 'crosshair')
        self.assertIs(self.root.focus_get().winfo_toplevel(),d.window)
        self.assert_normal_scene()

    def test_destroy_with_pending_timer_and_focus_is_safe(self):
        d=self.d
        d._start_canvas_pan(type('Event',(),dict(x=200,y=200))())
        d._drag_canvas_pan(type('Event',(),dict(x=203,y=201))())
        d._on_pan_focus_out(None)
        d.preview_window.destroy()
        self.root.update()
        self.assertFalse(d.preview_interaction.pan_active)
        self.assertFalse(d.render_scheduler.pending)
        self.assertEqual(self.errors,[])

    def test_resize_fit_and_replacement_discard_late_release(self):
        d=self.d
        for operation in ('resize','fit','replace','wheel'):
            with self.subTest(operation=operation):
                d._start_canvas_pan(type('Event',(),dict(x=200,y=200))())
                d._drag_canvas_pan(type('Event',(),dict(x=205,y=202))())
                if operation=='resize':
                    d.preview_window.geometry('730x510+220+80')
                elif operation=='fit':
                    d._on_canvas_middle_double_click()
                elif operation=='wheel':
                    d._on_canvas_mousewheel(type('Event',(),dict(x=300,y=250,delta=120))())
                else:
                    d._create_preview_canvas(d.preview_window)
                self.pump()
                expected=d.preview_view_bounds
                d._end_canvas_pan(type('Event',(),dict(x=900,y=900))())
                self.pump()
                self.assertEqual(d.preview_view_bounds,expected)
                self.assertFalse(d.preview_interaction.pan_active)
                self.assert_normal_scene()

    def test_iconify_preserves_latest_target_and_remaps_without_replay(self):
        d=self.d
        d._start_canvas_pan(type('Event',(),dict(x=200,y=200))())
        d._drag_canvas_pan(type('Event',(),dict(x=205,y=202))())
        expected=d._pan_gesture.target
        d._hide_preview_window()
        self.pump()
        self.assertFalse(d.preview_interaction.pan_active)
        for a,b in zip(d.preview_view_bounds,expected): self.assertAlmostEqual(a,b,delta=1e-8)
        self.assertFalse(d.canvas.winfo_viewable())
        self.assertEqual(d._preview_canvas_frame.cget('cursor'), 'crosshair')
        d._end_canvas_pan(type('Event',(),dict(x=900,y=900))())
        d.preview_window.deiconify()  # Explicit reopen by the test, not production cleanup.
        self.pump()
        for a,b in zip(d.preview_view_bounds,expected): self.assertAlmostEqual(a,b,delta=1e-8)
        self.assert_normal_scene()

    def test_pan_cursor_is_inherited_without_reconfiguring_canvas(self):
        d = self.d
        frame = d._preview_canvas_frame
        toolbar = self.tk.Frame(d.preview_window)
        button = self.tk.Button(toolbar, text='toolbar')
        self.assertIs(d.canvas.master, frame)
        self.assertEqual(d.canvas.cget('cursor'), '')
        self.assertEqual(frame.cget('cursor'), 'crosshair')
        self.assertEqual(toolbar.cget('cursor'), '')
        self.assertIs(toolbar.master, d.preview_window)
        self.assertIsNot(button.master, frame)
        before = d.performance_diagnostics.full_scene_rebuilds
        with patch.object(d.canvas, 'configure', wraps=d.canvas.configure) as configure:
            d.canvas.event_generate('<ButtonPress-2>', x=200, y=200, time=2000000)
            self.assertEqual(frame.cget('cursor'), 'fleur')
            d.canvas.event_generate('<B2-Motion>', x=203, y=201, state=0x0200, time=2000017)
            self.pump()
            self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
            self.assertTrue(d.canvas_candidate_hit_points)
            self.assertTrue(d.canvas_error_source_hit_lines)
            d.canvas.event_generate('<ButtonRelease-2>', x=203, y=201,
                                    state=0x0200, time=2000034)
            self.pump()
            self.assertEqual(frame.cget('cursor'), 'crosshair')
            self.assertEqual(d.canvas.cget('cursor'), '')
            self.assertFalse(any('cursor' in call.kwargs for call in configure.call_args_list))
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before+1)
        self.assert_normal_scene()

    def test_cursor_owner_replacement_and_no_motion_cleanup(self):
        d = self.d
        for _ in range(3):
            old_frame = d._preview_canvas_frame
            old_canvas = d.canvas
            d._start_canvas_pan(type('Event', (), dict(x=200, y=200))())
            self.assertEqual(old_frame.cget('cursor'), 'fleur')
            d._create_preview_canvas(d.preview_window)
            self.pump()
            self.assertFalse(old_frame.winfo_exists())
            self.assertFalse(old_canvas.winfo_exists())
            self.assertIs(d.canvas.master, d._preview_canvas_frame)
            self.assertEqual(d._preview_canvas_frame.cget('cursor'), 'crosshair')
            frames = [w for w in d.preview_window.winfo_children() if isinstance(w, self.tk.Frame)]
            self.assertEqual(frames, [d._preview_canvas_frame])
        before = d.performance_diagnostics.full_scene_rebuilds
        d._start_canvas_pan(type('Event', (), dict(x=200, y=200))())
        d._end_canvas_pan(type('Event', (), dict(x=200, y=200))())
        self.pump()
        self.assertEqual(d.performance_diagnostics.full_scene_rebuilds, before)
        self.assertEqual(d._preview_canvas_frame.cget('cursor'), 'crosshair')
        self.assert_normal_scene()


if __name__=='__main__':
    unittest.main()
