"""Call-local reuse of the unchanged exact finite-line projection.

This is computation geometry, never a raw source/authority lookup. Each owner
is one canonical root call; nothing is retained by a result or serializer.
"""
from contextlib import contextmanager
from fractions import Fraction
import math
import struct
from types import FunctionType
from typing import NamedTuple


class _SupportGeometryValues(NamedTuple):
    squared_length: Fraction
    geometry_key: tuple
    line: tuple


class _RootSupportValues:
    """Only three existing pure properties, never provenance or authority."""
    def __init__(self):
        self._original = self._dependencies()
        self._values = {}
        self._active = True
        self._executions = 0

    @staticmethod
    def _dependencies():
        from .corner_brace_visible_support import _FiniteSupport
        return (_FiniteSupport, getattr(_FiniteSupport, 'exact_line', None),
                getattr(_FiniteSupport, 'squared_length', None),
                getattr(_FiniteSupport, 'geometry_key', None), getattr(_FiniteSupport, 'line', None),
                _RootSupportValues._compute, _RootSupportValues._immutable)

    @staticmethod
    def _compute(support):
        # Use the original getters and their exact arithmetic, not a second
        # implementation of line reconstruction or representative ranking.
        return _SupportGeometryValues(support.squared_length, support.geometry_key, support.line)

    @staticmethod
    def _immutable(value):
        return (type(value) is _SupportGeometryValues and type(value.squared_length) is Fraction
            and type(value.geometry_key) is tuple and len(value.geometry_key) == 2
            and all(type(p) is tuple and len(p) == 2 and all(type(v) is Fraction for v in p)
                    for p in value.geometry_key)
            and type(value.line) is tuple and len(value.line) == 2
            and all(type(p) is tuple and len(p) == 2
                    and all(type(v) is float and math.isfinite(v) for v in p) for p in value.line))

    def __call__(self, support):
        if not self._active:
            raise RuntimeError('Finite support scalar owner has expired')
        if (self._dependencies() != _VERIFIED_SUPPORT_VALUE_BINDINGS
                or self._original != _VERIFIED_SUPPORT_VALUE_BINDINGS
                or type(support) is not self._original[0]
                or type(support.line_key) is not tuple or len(support.line_key) != 3
                or any(type(v) is not int for v in support.line_key)
                or type(support.start) is not Fraction or type(support.end) is not Fraction):
            self._executions += 1
            return self._compute(support)
        # These are ALL fields read by the three original properties. Raw
        # atoms/relations/IDs are deliberately not a geometry vote or proof.
        key = (support.line_key,
               (support.start.numerator, support.start.denominator),
               (support.end.numerator, support.end.denominator))
        if key in self._values:
            return self._values[key]
        self._executions += 1
        result = self._compute(support)
        if self._immutable(result):
            self._values[key] = result
        return result

    def close(self):
        self._active = False
        self._values.clear()


_VERIFIED_SUPPORT_VALUE_BINDINGS = _RootSupportValues._dependencies()


def _scalar_owner(projection):
    owner = getattr(projection, '_support_values', None) if type(projection) is FunctionType else None
    return owner if type(owner) is _RootSupportValues else None


def _support_line(support, projection):
    owner = _scalar_owner(projection)
    return owner(support).line if owner is not None else support.line


def _support_geometry_key(support, projection):
    owner = _scalar_owner(projection)
    return owner(support).geometry_key if owner is not None else support.geometry_key


def _support_squared_length(support, projection):
    owner = _scalar_owner(projection)
    return owner(support).squared_length if owner is not None else support.squared_length


@contextmanager
def _root_support_projection():
    from . import corner_brace_visible_support as source

    def dependencies():
        return (source._supports_for_lines, source._union_supports,
                source._exact_interval, source._finite_input, source._FiniteSupport)

    original = dependencies()
    values = {}
    active = True
    support_values = _RootSupportValues()

    def project(lines):
        if not active:
            raise RuntimeError('Finite support projection owner has expired')
        if (dependencies() != original or original[-1] is not _VERIFIED_SUPPORT_VALUE_BINDINGS[0]
                or type(lines) is not tuple
                or any(not source._finite_input(line) for line in lines)):
            return source._supports_for_lines(lines)
        # Preserve argument/endpoint order, numeric type and every float bit,
        # including signed zero. No geometric/tolerance equality is a key.
        key = tuple(tuple(tuple((type(v), struct.pack('>d', v) if type(v) is float else v)
                                for v in point) for point in line) for line in lines)
        if key in values:
            return values[key]
        result = source._supports_for_lines(lines)  # Exceptions are not stored.
        if type(result) is tuple and all(type(s) is original[-1] for s in result):
            values[key] = result
        return result

    project._support_values = support_values
    try:
        yield project
    finally:
        active = False
        values.clear()
        support_values.close()
