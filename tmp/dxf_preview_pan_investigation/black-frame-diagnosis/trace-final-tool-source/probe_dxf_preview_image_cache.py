"""Isolated, own-window native image capture gate; never imported by product.

Does not capture the desktop, enumerate other apps, install dependencies, or
change DXF rendering. A successful API return is NOT evidence of a valid frame.
"""
from __future__ import annotations

import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import threading
import time

from PIL import Image, ImageGrab, __version__ as pillow_version


class BITMAPINFOHEADER(C.Structure):
    _fields_ = [('size', W.DWORD), ('width', W.LONG), ('height', W.LONG),
               ('planes', W.WORD), ('bits', W.WORD), ('compression', W.DWORD),
               ('image_size', W.DWORD), ('xppm', W.LONG), ('yppm', W.LONG),
               ('used', W.DWORD), ('important', W.DWORD)]


class OwnWindowCapture:
    """PrintWindow into a bounded DIB, with explicit handle cleanup and PID guard."""

    def __init__(self):
        self.thread = threading.get_ident()
        self.user = C.WinDLL('user32', use_last_error=True)
        self.gdi = C.WinDLL('gdi32', use_last_error=True)
        self.kernel = C.WinDLL('kernel32', use_last_error=True)
        signatures = (
            (self.user.GetWindowThreadProcessId, [W.HWND, C.POINTER(W.DWORD)], W.DWORD),
            (self.user.GetClientRect, [W.HWND, C.POINTER(W.RECT)], W.BOOL),
            (self.user.GetWindowRect, [W.HWND, C.POINTER(W.RECT)], W.BOOL),
            (self.user.GetDC, [W.HWND], W.HDC),
            (self.user.ReleaseDC, [W.HWND,W.HDC], C.c_int),
            (self.user.PrintWindow, [W.HWND,W.HDC,W.UINT], W.BOOL),
            (self.user.GetGuiResources, [W.HANDLE,W.DWORD], W.DWORD),
            (self.gdi.CreateCompatibleDC, [W.HDC], W.HDC),
            (self.gdi.CreateDIBSection, [W.HDC,C.POINTER(BITMAPINFOHEADER),W.UINT,
                C.POINTER(C.c_void_p),W.HANDLE,W.DWORD], W.HBITMAP),
            (self.gdi.SelectObject, [W.HDC,W.HANDLE], W.HANDLE),
            (self.gdi.DeleteObject, [W.HANDLE], W.BOOL),
            (self.gdi.DeleteDC, [W.HDC], W.BOOL),
            (self.kernel.GetCurrentProcess, [], W.HANDLE),
        )
        for function, args, result in signatures:
            function.argtypes, function.restype = args, result

    def check(self, hwnd):
        assert threading.get_ident() == self.thread
        pid = W.DWORD()
        self.user.GetWindowThreadProcessId(hwnd, C.byref(pid))
        if not hwnd or pid.value != os.getpid():
            raise ValueError('capture is limited to this test process')

    def rect(self, hwnd, *, client=True):
        self.check(hwnd)
        rect = W.RECT()
        fn = self.user.GetClientRect if client else self.user.GetWindowRect
        if not fn(hwnd, C.byref(rect)):
            raise C.WinError(C.get_last_error())
        return (rect.left,rect.top,rect.right,rect.bottom)

    def print_window(self, hwnd, flags):
        self.check(hwnd)
        x0,y0,x1,y1 = self.rect(hwnd)
        width,height = x1-x0,y1-y0
        if not (0 < width <= 2000 and 0 < height <= 1500):
            raise ValueError('invalid or oversized capture')
        source_dc = memory_dc = bitmap = previous = None
        try:
            source_dc = self.user.GetDC(hwnd)  # Device format only; no desktop DC or BitBlt.
            memory_dc = self.gdi.CreateCompatibleDC(source_dc)
            if not source_dc or not memory_dc:
                raise C.WinError(C.get_last_error())
            info=BITMAPINFOHEADER(C.sizeof(BITMAPINFOHEADER),width,-height,1,32,0,0,0,0,0,0)
            bits=C.c_void_p()
            bitmap=self.gdi.CreateDIBSection(source_dc,C.byref(info),0,C.byref(bits),None,0)
            if not bitmap or not bits.value:
                raise C.WinError(C.get_last_error())
            previous=self.gdi.SelectObject(memory_dc,bitmap)
            C.memset(bits.value,0xCE,width*height*4)
            ok=bool(self.user.PrintWindow(hwnd,memory_dc,flags))
            if not ok:
                raise OSError('PrintWindow returned false')
            data=C.string_at(bits.value,width*height*4)
            return Image.frombytes('RGB',(width,height),data,'raw','BGRX'),dict(api_success=ok)
        finally:
            if previous and memory_dc:self.gdi.SelectObject(memory_dc,previous)
            if bitmap:self.gdi.DeleteObject(bitmap)
            if memory_dc:self.gdi.DeleteDC(memory_dc)
            if source_dc:self.user.ReleaseDC(hwnd,source_dc)

    def pillow_window(self, hwnd):
        self.check(hwnd)
        return ImageGrab.grab(window=hwnd),dict(api_success=True)

    def resources(self):
        process=self.kernel.GetCurrentProcess()
        return dict(gdi=self.user.GetGuiResources(process,0),user=self.user.GetGuiResources(process,1))


def gate(output: Path) -> dict:
    import tkinter as tk
    root=tk.Tk()
    root.withdraw()
    errors=[]
    root.report_callback_exception=lambda *error:errors.append(str(error))
    capture=OwnWindowCapture()
    window=tk.Toplevel(root)
    window.title('DXF image-cache capture gate (owned test surface)')
    window.overrideredirect(True)
    window.geometry('420x280+30+30')
    canvas=tk.Canvas(window,width=420,height=280,background='white',highlightthickness=0,borderwidth=0)
    canvas.pack(fill='both',expand=True)
    red=canvas.create_rectangle(10,10,90,70,fill='#dc143c',outline='')
    canvas.create_rectangle(110,10,190,70,fill='#1565c0',outline='')
    canvas.create_rectangle(210,10,290,70,fill='#008000',outline='')
    canvas.create_line(10,100,390,100,fill='#111111',dash=(4,3),width=3,arrow='last')
    canvas.create_text(20,140,text='DXF / \u5716\u9762 123',anchor='nw',font=('Microsoft JhengHei',14))
    canvas.create_text(360,200,text='Y1A',angle=90,font=('Arial',14))
    canvas.create_line(15,240,300,160,fill='#ff8c00',width=7)
    canvas.create_rectangle(40,230,150,260,fill='#80deea',outline='#006064')
    occluder=tk.Toplevel(root)
    occluder.title('Owned occlusion control')
    occluder.overrideredirect(True)
    occluder.geometry('420x280+30+30')
    tk.Canvas(occluder,background='#ff00ff',highlightthickness=0).pack(fill='both',expand=True)
    occluder.withdraw()
    rows=[]
    report=dict(python=sys.version,platform=platform.platform(),pillow=pillow_version,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        stage='capture_gate',scope='owned synthetic windows only',rows=rows)
    def drain():
        root.update()
        assert not errors,errors
    try:
        drain()
        report.update(tk=root.tk.call('info','patchlevel'),scaling=root.tk.call('tk','scaling'))
        child=canvas.winfo_id()
        wrapper=int(window.wm_frame(),16)
        methods={
            'print_child_client':lambda:capture.print_window(child,1),
            'print_child_fullcontent':lambda:capture.print_window(child,3),
            'print_wrapper_fullcontent':lambda:capture.print_window(wrapper,3),
            'pillow_wrapper':lambda:capture.pillow_window(wrapper),
        }
        report['handles_owned']=all(capture.check(h) is None for h in (child,wrapper))
        report['client_size']=capture.rect(child)
        references={}
        resource_before=capture.resources()
        for scenario in ('visible','occluded','occluded_fresh','visible_fresh','offscreen','hidden'):
            if scenario=='occluded':
                occluder.deiconify()
                occluder.lift(window)
            elif scenario=='occluded_fresh':
                canvas.itemconfigure(red,fill='#eeee00')
            elif scenario=='visible_fresh':
                occluder.withdraw()
                window.lift()
            elif scenario=='offscreen':
                window.geometry('420x280+20000+20000')
            elif scenario=='hidden':
                window.withdraw()
            drain()
            for name,fn in methods.items():
                row=dict(method=name,scenario=scenario,viewable=bool(canvas.winfo_viewable()),
                         source_rect=capture.rect(child,client=False),resources_before=capture.resources())
                start=time.perf_counter()
                im=None
                try:
                    im,details=fn()
                    row.update(details)
                    row['ms']=(time.perf_counter()-start)*1000
                    row['size']=im.size
                    row['sha256']=hashlib.sha256(im.tobytes()).hexdigest()
                    red_color=(220,20,60) if scenario in ('visible','occluded') else (238,238,0)
                    expected={(30,30):red_color,(130,30):(21,101,192),
                              (230,30):(0,128,0),(400,270):(255,255,255)}
                    row['samples']={str(p):im.getpixel(p) for p in expected
                                    if p[0]<im.width and p[1]<im.height}
                    row['known_pixels_equal']=im.size==(420,280) and all(
                        im.getpixel(point)==color for point,color in expected.items())
                    reference=references.get((name,'base' if scenario=='occluded' else 'fresh'))
                    row['same_frame_as_visible_reference']=(row['sha256']==reference if reference else None)
                    if scenario in ('visible','visible_fresh'):
                        references[name,'base' if scenario=='visible' else 'fresh']=row['sha256']
                    # Evidence comes exclusively from this synthetic test surface.
                    im.save(output/f'{name}-{scenario}.png')
                except Exception as exc:
                    row.update(ms=(time.perf_counter()-start)*1000,error=str(exc),known_pixels_equal=False)
                finally:
                    if im is not None:im.close()
                row['resources_after']=capture.resources()
                rows.append(row)
                print(name,scenario,'known pixels',row['known_pixels_equal'],
                      'size',row.get('size'),'error',row.get('error'),flush=True)
        # Compare updated occluded capture against the later unobstructed frame.
        for row in rows:
            if row['scenario']=='occluded_fresh':
                row['same_frame_as_visible_reference']=row.get('sha256')==references.get((row['method'],'fresh'))
        qualified=[]
        for name in methods:
            selected=[r for r in rows if r['method']==name]
            required=[r for r in selected if r['scenario']!='hidden']
            good=all(r['known_pixels_equal'] for r in required)
            good &= all(r['same_frame_as_visible_reference'] for r in required
                        if r['scenario'] in ('occluded','occluded_fresh','offscreen'))
            good &= all(r['source_rect'][0]>root.winfo_screenwidth() for r in required
                        if r['scenario']=='offscreen')
            if good:qualified.append(name)
        # Warm up then repeat only this process's methods. Growth is a rejection,
        # even when the pixels look valid (e.g. a capture helper leaks USER handles).
        window.geometry('420x280+30+30')
        window.deiconify()
        drain()
        stress=[]
        for name in tuple(qualified):
            for _ in range(3):
                im,_=methods[name]()
                im.close()
            drain()
            before=capture.resources()
            hashes=[]
            for _ in range(30):
                im,_=methods[name]()
                hashes.append(hashlib.sha256(im.tobytes()).hexdigest())
                im.close()
            drain()
            after=capture.resources()
            same=all(h==references.get((name,'fresh')) for h in hashes)
            bounded=after['gdi']<=before['gdi'] and after['user']<=before['user']
            stress.append(dict(method=name,repeats=30,before=before,after=after,
                               same_pixels=same,no_handle_growth=bounded))
            if not (same and bounded):qualified.remove(name)
        report['capture_stress']=stress
        report['qualified_methods']=qualified
        report['resources_before']=resource_before
        report['resources_after']=capture.resources()
        report['callback_errors']=errors
        report['disposition']='capture_pass' if qualified else 'capture_rejected'
        report['later_gates']='not run: capture gate first'
        report['limitation']='Hidden capture may reject safely; no desktop fallback is permitted.'
        return report
    finally:
        root.destroy()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    report=gate(args.output)
    (args.output/'capture-gate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('CAPTURE GATE:',report['disposition'],report['qualified_methods'],flush=True)


if __name__=='__main__':
    main()
