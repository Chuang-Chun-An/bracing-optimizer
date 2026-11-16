"""Trace the original failed fixture with isolated capture/barrier substitutions.

All output is diagnostic-only, even if an inner fixture matrix happens to pass.
The rejected prototype source and product source remain unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--barrier', choices=('none', 'dest_gdi', 'capture_dwm', 'warm_dwm'), required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import dxf_preview_image_cache_experiment as experiment
    import probe_dxf_preview_image_fixtures as fixtures
    from investigate_dxf_preview_capture import PairedCapture, sha
    records = []
    active = None
    original_prepare = experiment.ImageCache.prepare
    original_argv = sys.argv
    sources = {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        for name in (Path(__file__).name, 'investigate_dxf_preview_capture.py',
                     'dxf_preview_image_cache_experiment.py', 'probe_dxf_preview_image_cache.py',
                     'probe_dxf_preview_image_fixtures.py')}

    class TraceCapture(PairedCapture):
        def print_window(self, hwnd, flags):
            details = dict(hwnd=hwnd, flags=flags, preparing_cache=active is not None,
                           source_rect=self.rect(hwnd, client=False))
            if args.barrier == 'capture_dwm':
                details['source_gdi_success'] = bool(self.gdi.GdiFlush())
                details['dwm_hresult'] = self.dwm.DwmFlush()
            first, second, raw = self.paired(hwnd, flags)
            details.update(raw, before_sha256=sha(first), after_sha256=sha(second),
                before_extrema=first.getextrema(), after_extrema=second.getextrema())
            if active is not None and active.canvas is not None:
                details.update(clone_items=len(active.canvas.find_all()),
                               background=active.canvas.cget('background'))
            records.append(details)
            # Pre-flush snapshot is trace evidence only; never upload it.
            # 'none' means no SOURCE fence, not an unsynchronized destination.
            first.close()
            return second, details

    def prepare(cache, drain, **kwargs):
        nonlocal active
        active = cache
        barriers = []
        def traced_drain():
            drain()
            if args.barrier == 'warm_dwm' and cache.canvas is not None and cache.window is not None:
                canvas = cache.canvas
                if canvas.winfo_viewable() and canvas.winfo_rootx() >= 0 and canvas.winfo_rooty() >= 0:
                    cap = cache.capture
                    barriers.append(dict(source_gdi_success=bool(cap.gdi.GdiFlush()),
                                         dwm_hresult=cap.dwm.DwmFlush(), rect=cap.rect(canvas.winfo_id(), client=False)))
        try:
            result = original_prepare(cache, traced_drain, **kwargs)
            records.append(dict(preparation_barriers=barriers))
            return result
        finally:
            active = None

    args.output.mkdir(parents=True, exist_ok=True)
    try:
        sys.argv = [str(Path(fixtures.__file__)), '--output', str(args.output)]
        with patch.object(experiment, 'OwnWindowCapture', TraceCapture), patch.object(experiment.ImageCache, 'prepare', prepare):
            fixtures.main()
    finally:
        sys.argv = original_argv
        path = args.output/'fixtures.json'
        original = json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
        report = dict(disposition='diagnostic_only', barrier=args.barrier,
            observed_fixture_disposition=original.get('disposition') if original else 'exception',
            tool_hashes=sources, captures=records, fixture_result=original,
            qualification_scope='runtime substitutions: not a product/prototype qualification report')
        # Prevent this substituted-runtime result from satisfying the benchmark's
        # original-source gate merely because the unmodified file SHA matches.
        path.write_text(json.dumps(report, indent=2), encoding='utf-8')
        (args.output/'fixture-diagnosis.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('DIAGNOSTIC', args.barrier, report['observed_fixture_disposition'], flush=True)


if __name__ == '__main__':
    main()
