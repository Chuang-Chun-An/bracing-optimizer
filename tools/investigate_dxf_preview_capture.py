"""Own-window capture diagnosis, never imported by the product.

One PrintWindow / one DIB: read before and after GdiFlush without recapturing.
The unsynchronized bytes are diagnostic evidence only, never presented as UI.
Known full-frame rectangles identify incomplete/stale captures independently.
"""
from __future__ import annotations

import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from PIL import Image

from probe_dxf_preview_image_cache import OwnWindowCapture, BITMAPINFOHEADER


class PairedCapture(OwnWindowCapture):
    def __init__(self) -> None:
        super().__init__()
        self.gdi.GdiFlush.argtypes, self.gdi.GdiFlush.restype = [], W.BOOL
        self.dwm = C.WinDLL('dwmapi')
        self.dwm.DwmFlush.argtypes, self.dwm.DwmFlush.restype = [], C.c_long

    def paired(self, hwnd: int, flags: int = 3) -> tuple[Image.Image, Image.Image, dict]:
        self.check(hwnd)
        _, _, width, height = self.rect(hwnd)
        if not (0 < width <= 2000 and 0 < height <= 1500):
            raise ValueError('invalid or oversized capture')
        source_dc = memory_dc = bitmap = previous = None
        try:
            source_dc = self.user.GetDC(hwnd)
            memory_dc = self.gdi.CreateCompatibleDC(source_dc)
            if not source_dc or not memory_dc:
                raise C.WinError(C.get_last_error())
            info = BITMAPINFOHEADER(C.sizeof(BITMAPINFOHEADER), width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
            bits = C.c_void_p()
            bitmap = self.gdi.CreateDIBSection(source_dc, C.byref(info), 0, C.byref(bits), None, 0)
            if not bitmap or not bits.value:
                raise C.WinError(C.get_last_error())
            previous = self.gdi.SelectObject(memory_dc, bitmap)
            if not previous:
                raise C.WinError(C.get_last_error())
            C.memset(bits.value, 0xCE, width*height*4)
            started = time.perf_counter_ns()
            ok = bool(self.user.PrintWindow(hwnd, memory_dc, flags))
            # Intentionally reproduce the previous direct-read path FIRST.
            before = C.string_at(bits.value, width*height*4)
            read_ns = time.perf_counter_ns()
            flushed = bool(self.gdi.GdiFlush())
            after = C.string_at(bits.value, width*height*4)
            finished = time.perf_counter_ns()
            # Decode only after both reads, avoiding unrelated GDI side effects.
            first = Image.frombytes('RGB', (width, height), before, 'raw', 'BGRX')
            second = Image.frombytes('RGB', (width, height), after, 'raw', 'BGRX')
            return first, second, dict(api_success=ok, gdi_flush_success=flushed,
                print_and_first_read_ms=(read_ns-started)/1e6,
                flush_and_second_read_ms=(finished-read_ns)/1e6,
                same_raw_bytes=before == after)
        finally:
            self.gdi.GdiFlush()
            if previous and memory_dc:
                self.gdi.SelectObject(memory_dc, previous)
            if bitmap:
                self.gdi.DeleteObject(bitmap)
            if memory_dc:
                self.gdi.DeleteDC(memory_dc)
            if source_dc:
                self.user.ReleaseDC(hwnd, source_dc)


def sha(image: Image.Image) -> str:
    return hashlib.sha256(image.tobytes()).hexdigest()


def pattern(canvas, frame: int, width: int, height: int, *, empty: bool = False) -> Image.Image:
    """Known synthetic rectangle pixels, not an engineering drawing renderer."""
    background = (255, 255, 255) if empty else (230+frame % 20, 210+(frame//20) % 20, 180+(frame//400) % 20)
    color = '#%02x%02x%02x' % background
    canvas.configure(background=color)
    canvas.delete('all')
    expected = Image.new('RGB', (width, height), background)
    if not empty:
        boxes = [((8, 8, 88, 68), (20+frame % 200, 40, 100)),
                 ((width//2, height//2, width-8, height-8), (0, 128, 64))]
        for box, fill in boxes:
            canvas.create_rectangle(*box, fill='#%02x%02x%02x' % fill, outline='')
            expected.paste(fill, box)
    return expected


def run(output: Path, count: int, reverse: bool) -> dict:
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *args: errors.append(str(args))
    capture = PairedCapture()
    report = dict(pid=os.getpid(), python=sys.version, tk=root.tk.call('info', 'patchlevel'),
        scaling=root.tk.call('tk', 'scaling'), rows=[], callback_errors=errors,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        capture_base_sha256=hashlib.sha256(Path(__file__).with_name('probe_dxf_preview_image_cache.py').read_bytes()).hexdigest(),
        product_hashes={name: hashlib.sha256((Path(__file__).resolve().parents[1]/name).read_bytes()).hexdigest()
            for name in ('dxf_import/dialog.py', 'dxf_import/preview.py', 'dxf_import/preview_pan.py')},
        reverse=reverse, repetitions=count, scope='own synthetic HWNDs only; no product installation')
    width, height = 840, 600
    assert width <= root.winfo_screenwidth() and height <= root.winfo_screenheight()
    cover = tk.Toplevel(root)
    cover.title('Owned capture diagnosis occluder')
    cover.overrideredirect(True)
    cover.geometry(f'{width}x{height}+0+0')
    tk.Canvas(cover, background='#ff00ff', highlightthickness=0).pack(fill='both', expand=True)
    root.update()
    report['resources_before'] = capture.resources()
    variants = ('none', 'source_gdi', 'source_gdi_dwm', 'warm_gdi_dwm')
    scenarios = ('fresh_covered', 'warm_move_offscreen', 'rebuild_offscreen', 'fresh_offscreen', 'hidden', 'empty')
    if reverse:
        variants, scenarios = variants[::-1], scenarios[::-1]
    saved = set()
    previous_handles = set()
    try:
        for scenario in scenarios:
            for barrier in variants:
                for iteration in range(count):
                    frame = len(report['rows'])+1  # Unique across every scenario/barrier in this process.
                    trace = []
                    window = tk.Toplevel(root)
                    window.overrideredirect(True)
                    window.geometry(f'{width}x{height}+0+0')
                    window.lower(cover)
                    canvas = tk.Canvas(window, highlightthickness=0, borderwidth=0)
                    canvas.pack(fill='both', expand=True)
                    for event_name in ('<Map>', '<Unmap>', '<Configure>', '<Expose>', '<Destroy>'):
                        canvas.bind(event_name, lambda event, name=event_name: trace.append(dict(
                            name=name, ns=time.perf_counter_ns(), width=getattr(event, 'width', None),
                            height=getattr(event, 'height', None))))
                    expected = pattern(canvas, frame, width, height, empty=scenario == 'empty')
                    initial_sha = sha(expected)
                    first = second = None
                    try:
                        if scenario == 'fresh_offscreen':
                            window.geometry(f'{width}x{height}+20000+20000')
                        root.update()
                        warm_hresult = None
                        if barrier == 'warm_gdi_dwm':
                            assert capture.gdi.GdiFlush()
                            warm_hresult = capture.dwm.DwmFlush()
                        if scenario in ('warm_move_offscreen', 'rebuild_offscreen'):
                            window.geometry(f'{width}x{height}+20000+20000')
                            root.update()
                        if scenario == 'rebuild_offscreen':
                            expected.close()
                            expected = pattern(canvas, frame+1000, width, height)
                            root.update()
                        if scenario == 'hidden':
                            window.withdraw()
                            root.update()
                        row = dict(scenario=scenario, barrier=barrier, iteration=iteration,
                            frame=frame, hwnd=canvas.winfo_id(), viewable=bool(canvas.winfo_viewable()),
                            rect=capture.rect(canvas.winfo_id(), client=False), items=len(canvas.find_all()), events=trace)
                        row.update(initial_sha256=initial_sha, warm_dwm_hresult=warm_hresult)
                        row['hwnd_reused'] = row['hwnd'] in previous_handles
                        previous_handles.add(row['hwnd'])
                        if barrier != 'none':
                            row['source_gdi_flush_success'] = bool(capture.gdi.GdiFlush())
                        if barrier == 'source_gdi_dwm':
                            row['dwm_flush_hresult'] = capture.dwm.DwmFlush()
                        first, second, details = capture.paired(canvas.winfo_id())
                        row.update(details)
                        expected_sha = sha(expected)
                        row.update(expected_sha256=expected_sha, before_sha256=sha(first), after_sha256=sha(second),
                            before_equal=sha(first) == expected_sha, after_equal=sha(second) == expected_sha,
                            before_extrema=first.getextrema(), after_extrema=second.getextrema())
                        row['stale_initial_frame'] = initial_sha != expected_sha and sha(second) == initial_sha
                        if not row['after_equal']:
                            # Same HWND/frame, no intervening Tk update or draw.
                            # Alternate an immediate retry and a documented fence;
                            # a retry's success alone is not completion evidence.
                            rescue = 'repeat' if iteration % 2 == 0 else 'dwm'
                            if rescue == 'dwm':
                                row['rescue_dwm_hresult'] = capture.dwm.DwmFlush()
                            retry_first, retry_second, retry_details = capture.paired(canvas.winfo_id())
                            try:
                                row['rescue'] = dict(method=rescue, equal=sha(retry_second) == expected_sha,
                                    sha256=sha(retry_second), **retry_details)
                            finally:
                                retry_first.close()
                                retry_second.close()
                        if not row['before_equal'] or not row['after_equal']:
                            key = scenario+'-'+barrier
                            if key not in saved:
                                first.save(output/(key+'-before.png'))
                                second.save(output/(key+'-after.png'))
                                expected.save(output/(key+'-expected.png'))
                                saved.add(key)
                        report['rows'].append(row)
                    finally:
                        if first is not None:
                            first.close()
                        if second is not None:
                            second.close()
                        expected.close()
                        window.destroy()
                        root.update()
                selected = [r for r in report['rows'] if r['scenario'] == scenario and r['barrier'] == barrier]
                print(scenario, barrier, 'pre/post wrong', sum(not r['before_equal'] for r in selected),
                      sum(not r['after_equal'] for r in selected), '/', count, flush=True)
        assert not errors, errors
        report['resources_after'] = capture.resources()
        report['disposition'] = 'diagnosis_complete_not_product_qualification'
        return report
    finally:
        (output/'diagnosis.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        root.destroy()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--count', type=int, default=20)
    parser.add_argument('--reverse', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    run(args.output, args.count, args.reverse)
