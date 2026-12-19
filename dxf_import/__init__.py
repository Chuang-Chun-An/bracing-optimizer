"""Stable public API for the DXF import subsystem.

Implementation helpers live in their owning modules.  Keeping this facade
small prevents presentation, recognition, and review internals from becoming
accidental cross-package contracts.

Public names load their owner module on first access (PEP 562), so importing
any ``dxf_import`` submodule does not pull in the Tk dialog.
"""

from importlib import import_module as _import_module


_PUBLIC_API = {
    "CoordinateSystem": "dxf_import.models",
    "DXFImportDialog": "dxf_import.dialog",
    "DXFImportDialogOutcome": "dxf_import.dialog",
    "DXFImportError": "dxf_import.models",
    "DXFImportResult": "dxf_import.models",
    "GeometryTolerances": "dxf_import.models",
    "import_dxf": "dxf_import.importer",
    "read_dxf_layers": "dxf_import.importer",
    "review_state_matches_source": "dxf_import.source_exclusion",
    "source_file_fingerprint": "dxf_import.source_exclusion",
}

__all__ = sorted(_PUBLIC_API)


def __getattr__(name):
    owner = _PUBLIC_API.get(name)
    if owner is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(_import_module(owner), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__))
