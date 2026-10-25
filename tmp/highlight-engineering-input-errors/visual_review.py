"""Disposable real-window evidence, using in-memory fixtures only."""
from pathlib import Path
import sys
import ctypes
from ctypes import wintypes as W
import json
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.stdout.reconfigure(encoding='utf-8')
ctypes.windll.user32.SetProcessDPIAware()

import tkinter as tk
from tkinter import ttk, font
from PIL import Image
from tests import test_engineering_member_draft_gui as draft_gui

out = Path(__file__).parent
results = []


def screenshot(root, name):
    root.lift()
    root.update()
    # Capture only our test window's GDI rendering, even when another app owns
    # foreground focus. Desktop screenshots cannot establish window evidence.
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.GetDC.argtypes = [W.HWND]; u.GetDC.restype = W.HDC
    u.ReleaseDC.argtypes = [W.HWND, W.HDC]
    g.CreateCompatibleDC.argtypes = [W.HDC]; g.CreateCompatibleDC.restype = W.HDC
    g.CreateCompatibleBitmap.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int]; g.CreateCompatibleBitmap.restype = W.HBITMAP
    g.SelectObject.argtypes = [W.HDC, W.HANDLE]; g.SelectObject.restype = W.HANDLE
    g.DeleteObject.argtypes = [W.HANDLE]; g.DeleteDC.argtypes = [W.HDC]
    u.PrintWindow.argtypes = [W.HWND, W.HDC, W.UINT]
    g.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, W.LPVOID, W.LPVOID, W.UINT]
    hwnd = root.winfo_id()
    rect = W.RECT()
    u.GetClientRect(hwnd, ctypes.byref(rect))
    width, height = rect.right, rect.bottom
    dc = u.GetDC(hwnd)
    memory = g.CreateCompatibleDC(dc)
    bitmap = g.CreateCompatibleBitmap(dc, width, height)
    previous = g.SelectObject(memory, bitmap)
    class Header(ctypes.Structure):
        _fields_ = [('size',W.DWORD),('width',W.LONG),('height',W.LONG),('planes',W.WORD),
                    ('bits',W.WORD),('compression',W.DWORD),('image_size',W.DWORD),
                    ('xppm',W.LONG),('yppm',W.LONG),('used',W.DWORD),('important',W.DWORD)]
    header = Header(40,width,-height,1,32,0,width*height*4,0,0,0,0)
    data = ctypes.create_string_buffer(width*height*4)
    try:
        assert u.PrintWindow(hwnd, memory, 3)
        assert g.GetDIBits(memory, bitmap, 0, height, data, ctypes.byref(header), 0) == height
        picture = Image.frombytes('RGB',(width,height),data.raw,'raw','BGRX')
        picture.save(out / name)
    finally:
        g.SelectObject(memory,previous)
        g.DeleteObject(bitmap); g.DeleteDC(memory); u.ReleaseDC(hwnd,dc)


for percent in (100, 150):
    fixture = draft_gui.EngineeringMemberDraftGuiTests()
    fixture.setUp()
    try:
        a, root = fixture.app, fixture.root
        root.tk.call('tk', 'scaling', percent / 100 * 96 / 72)
        for name in font.names(root):
            current = font.nametofont(name, root=root)
            current.configure(size=current.cget('size'))
        width = min(round(1300 * percent / 100), root.winfo_screenwidth()-40)
        height = min(round(900 * percent / 100), root.winfo_screenheight()-90)
        root.geometry(f'{width}x{height}+10+10')
        a.strut_detail_vars['StartX'].set('abc')
        a.strut_detail_vars['FromWaler'].set('W2')
        a.required_joint_vars[1][0].set('not-a-position')
        a._apply_engineering_draft()
        root.update()
        screenshot(root, f'draft-{percent}-top.png')
        canvas = a._member_draft_buttons['struts'][0]
        while not isinstance(canvas, tk.Canvas):
            canvas = canvas.master
        canvas.yview_moveto(1)
        root.update()
        screenshot(root, f'draft-{percent}-bottom.png')
        text = a._engineering_problem_views['struts'][1]
        apply_button, cancel_button = a._member_draft_buttons['struts']
        bounds = (canvas.winfo_rooty(), canvas.winfo_rooty()+canvas.winfo_height())
        assert all(w.winfo_ismapped() and bounds[0] <= w.winfo_rooty()
                   and w.winfo_rooty()+w.winfo_height() <= bounds[1]
                   for w in (text, apply_button, cancel_button))
        assert str(a.required_joint_widgets[0][1].cget('state')) == 'disabled'
        assert all(marker.strip.winfo_ismapped() for marker in a._input_problem_markers)
        a._cancel_engineering_draft()
        a.struts[0]['TargetJackRegions'] = [99]
        a.struts[0]['ColumnPositions'] = '3000,3000,7000'
        fixture.select('struts', 0)
        a._current_project_check()
        canvas.yview_moveto(0)
        root.update()
        screenshot(root, f'warning-{percent}.png')
        dialog = fixture.open_jack()
        root.update()
        screenshot(dialog, f'jack-{percent}.png')
        fixture.button(dialog, '取消').invoke()
        a.struts[0]['TargetJackRegions'] = [2]
        a.struts[0]['ColumnPositions'] = '3000,7000'
        fixture.select('struts', 0)
        a._current_project_check()
        root.update()
        assert not a._input_problem_markers
        results.append({'percent': percent, 'tk_pixels_per_point': float(root.tk.call('tk','scaling')),
                        'theme': ttk.Style(root).theme_use(), 'screen': [root.winfo_screenwidth(),root.winfo_screenheight()],
                        'window': [width,height], 'restored_markers': len(a._input_problem_markers),
                        'native_window_dpi': ctypes.windll.user32.GetDpiForWindow(root.winfo_id())})
    finally:
        fixture.tearDown()
        fixture.doCleanups()

(out/'visual_review.json').write_text(json.dumps(results, ensure_ascii=False, indent=2),encoding='utf-8')
print(json.dumps(results, ensure_ascii=False))
