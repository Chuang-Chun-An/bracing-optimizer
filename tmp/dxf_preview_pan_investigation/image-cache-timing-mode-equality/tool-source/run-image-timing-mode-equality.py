"""Validate the exact timing mode (without clone diagnostic queries) separately."""
from pathlib import Path
import sys

project = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(project/'tools'), str(project)]
import dxf_preview_image_cache_experiment as experiment
import dxf_preview_pan_prepared_probe as prepared
import benchmark_dxf_preview_pan as benchmark

original_init = experiment.ManagedImageExperiment.__init__
def timing_init(self, *args, **options):
    options['verify_input'] = False
    original_init(self, *args, **options)
experiment.ManagedImageExperiment.__init__ = timing_init
experiment.OUTPUT_DIRECTORY = str(project/'tmp/dxf_preview_pan_investigation/image-cache-timing-mode-equality')
prepared.prepared_probe = experiment.pixel_gate
sys.argv = [str(project/'tools/benchmark_dxf_preview_pan.py'), '--module-root', str(project),
    '--source', str(next((project/'assets/sample_dxf').glob('Y1A*.dxf'))), '--output',
    str(Path(experiment.OUTPUT_DIRECTORY)/'benchmark.json'), '--product-pan-probe', '--rounds', '1']
benchmark.main()
