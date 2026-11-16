"""Certified predicates over exact-source projection expressions.

Engineering thresholds are exact. IEEE intervals enclose every operation;
Decimal intervals refine the *whole expression*, never a rounded result.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, localcontext, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction
from functools import lru_cache
import math


PROJECTION_REFINEMENT_TRIGGER_MM = 1e-9
PROJECTION_REFINEMENT_PRECISIONS = (80, 160, 320)


class ProjectionNumericUnresolved(ValueError):
    code = "NUMERIC_PROJECTION_UNRESOLVED"

    def __init__(self, outcome: ProjectedPredicateResult):
        self.outcome = outcome
        super().__init__(self.code)


@dataclass(frozen=True)
class ProjectionExpression:
    op: str
    args: tuple[ProjectionExpression, ...] = ()
    value: Fraction = Fraction(0)

    def __add__(self, other):
        return add(self, expression(other))

    __radd__ = __add__

    def __neg__(self):
        return multiply(expression(-1), self)

    def __sub__(self, other):
        return self + -expression(other)

    def __rsub__(self, other):
        return expression(other) + -self

    def __mul__(self, other):
        return multiply(self, expression(other))

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = expression(other)
        if other.op == "constant" and not other.value:
            raise ZeroDivisionError
        if self == other:
            return expression(1)
        if other.op == "constant":
            return multiply(self, expression(1 / other.value))
        return multiply(self, reciprocal(other))


def expression(value: ProjectionExpression | Fraction | int | float) -> ProjectionExpression:
    if isinstance(value, ProjectionExpression):
        return value
    return ProjectionExpression("constant", value=Fraction(value))


def add(*values: ProjectionExpression) -> ProjectionExpression:
    terms: dict[ProjectionExpression, Fraction] = {}
    constant = Fraction(0)
    pending = list(values)
    while pending:
        item = pending.pop()
        if item.op == "add":
            pending.extend(item.args)
        elif item.op == "constant":
            constant += item.value
        else:
            coefficient = Fraction(1)
            if item.op == "multiply" and item.args[0].op == "constant":
                coefficient = item.args[0].value
                item = item.args[1] if len(item.args) == 2 else ProjectionExpression("multiply", item.args[1:])
            terms[item] = terms.get(item, Fraction(0)) + coefficient
    result = [multiply(expression(c), item) for item, c in terms.items() if c]
    if constant:
        result.append(expression(constant))
    result.sort(key=repr)
    if not result:
        return expression(0)
    return result[0] if len(result) == 1 else ProjectionExpression("add", tuple(result))


def multiply(*values: ProjectionExpression) -> ProjectionExpression:
    coefficient = Fraction(1)
    factors = []
    pending = list(values)
    while pending:
        item = pending.pop()
        if item.op == "multiply":
            pending.extend(item.args)
        elif item.op == "constant":
            coefficient *= item.value
        else:
            inverse = ProjectionExpression("inverse", (item,))
            if inverse in factors:
                factors.remove(inverse)
            elif item.op == "inverse" and item.args[0] in factors:
                factors.remove(item.args[0])
            elif item.op == "sqrt" and item in factors:
                factors.remove(item)
                pending.append(item.args[0])
            else:
                factors.append(item)
    if not coefficient:
        return expression(0)
    factors.sort(key=repr)
    if not factors:
        return expression(coefficient)
    if coefficient != 1:
        factors.insert(0, expression(coefficient))
    return factors[0] if len(factors) == 1 else ProjectionExpression("multiply", tuple(factors))


def square_root(value: ProjectionExpression) -> ProjectionExpression:
    if value.op == "constant":
        if value.value < 0:
            raise ValueError("negative square root")
        n, d = math.isqrt(value.value.numerator), math.isqrt(value.value.denominator)
        if n*n == value.value.numerator and d*d == value.value.denominator:
            return expression(Fraction(n, d))
    return ProjectionExpression("sqrt", (value,))


def reciprocal(value: ProjectionExpression) -> ProjectionExpression:
    """Exact rationalization preserves equal projected boundaries as identities."""
    if value.op == "constant":
        return expression(1/value.value)
    if value.op == "inverse":
        return value.args[0]
    if value.op == "sqrt":
        return multiply(value, reciprocal(value.args[0]))
    if value.op == "multiply":
        return multiply(*(reciprocal(item) for item in value.args))
    return ProjectionExpression("inverse", (value,))


def absolute(value: ProjectionExpression) -> ProjectionExpression:
    if value.op == "constant":
        return expression(abs(value.value))
    return ProjectionExpression("absolute", (value,))


def _round(value, upper: bool, digits: int):
    if not digits:
        return math.nextafter(value, math.inf if upper else -math.inf)
    with localcontext() as ctx:
        ctx.prec = digits
        return value.next_plus() if upper else value.next_minus()


def _operation(a, b, op: str, upper: bool, digits: int):
    if not digits:
        value = a+b if op == "add" else a*b if op == "multiply" else a/b
        if not math.isfinite(value):
            raise ArithmeticError("nonfinite float interval")
        return _round(value, upper, digits)
    with localcontext() as ctx:
        ctx.prec = digits
        ctx.rounding = ROUND_CEILING if upper else ROUND_FLOOR
        return a+b if op == "add" else a*b if op == "multiply" else a/b


@lru_cache(maxsize=16384)
def evaluate_interval(node: ProjectionExpression, digits: int = 0):
    if node.op == "constant":
        if not digits:
            value = float(node.value)
            if not math.isfinite(value):
                raise ArithmeticError("nonfinite source")
            if Fraction(value) == node.value:
                return value, value
            return _round(value, False, 0), _round(value, True, 0)
        n, d = Decimal(node.value.numerator), Decimal(node.value.denominator)
        return _operation(n,d,"divide",False,digits), _operation(n,d,"divide",True,digits)
    values = [evaluate_interval(item, digits) for item in node.args]
    if node.op == "absolute":
        lo, hi = values[0]
        return (0*lo if lo <= 0 <= hi else min(abs(lo),abs(hi))), max(abs(lo),abs(hi))
    if node.op == "inverse":
        lo, hi = values[0]
        if lo <= 0 <= hi:
            raise ArithmeticError("interval division by zero")
        one = Decimal(1) if digits else 1.0
        return _operation(one,hi,"divide",False,digits), _operation(one,lo,"divide",True,digits)
    if node.op == "sqrt":
        lo, hi = values[0]
        if lo < 0:
            raise ArithmeticError("uncertified square root")
        with localcontext() as ctx:
            ctx.prec = digits or 80
            low = lo.sqrt() if digits else math.sqrt(lo)
            high = hi.sqrt() if digits else math.sqrt(hi)
        return max(0*lo, _round(low,False,digits)), _round(high,True,digits)
    lo, hi = values[0]
    for low, high in values[1:]:
        if node.op == "add":
            lo, hi = _operation(lo,low,"add",False,digits), _operation(hi,high,"add",True,digits)
        else:
            products = [(a,b) for a in (lo,hi) for b in (low,high)]
            lo = min(_operation(a,b,"multiply",False,digits) for a,b in products)
            hi = max(_operation(a,b,"multiply",True,digits) for a,b in products)
    return lo, hi


@dataclass(frozen=True)
class ProjectedPredicateResult:
    raw_value: float | None
    refined_value: str | None
    error_bound_mm: float | None
    method: str
    precision_digits: int
    verdict: bool | None

    @property
    def materialized_value(self) -> float:
        value = float(self.refined_value) if self.refined_value is not None else self.raw_value
        if value is None or not math.isfinite(value):
            raise ProjectionNumericUnresolved(self)
        return value


@dataclass(frozen=True)
class SupportProjectionNumericPolicy:
    refinement_trigger_mm: float = PROJECTION_REFINEMENT_TRIGGER_MM
    precisions: tuple[int, ...] = PROJECTION_REFINEMENT_PRECISIONS

    def compare(self, value: ProjectionExpression, threshold=0, *, inclusive: bool = True) -> ProjectedPredicateResult:
        threshold = Fraction(threshold)
        if value.op == "constant":
            verdict = value.value >= threshold if inclusive else value.value > threshold
            try:
                finite = float(value.value)
                error = abs(Fraction(finite)-value.value)
                bound = math.nextafter(float(error),math.inf) if error else 0.0
            except (OverflowError, ValueError):
                finite, bound = None, None
            with localcontext() as ctx:
                ctx.prec = max(self.precisions,default=80)
                refined = str(Decimal(value.value.numerator)/Decimal(value.value.denominator))
            return ProjectedPredicateResult(finite,refined,bound,"exact-identity",0,verdict)
        raw = None
        for digits in (0, *self.precisions):
            try:
                lo, hi = evaluate_interval(value, digits)
                with localcontext() as ctx:
                    ctx.prec = digits or 80
                    center = (lo+hi)/2
                    error = max(center-lo,hi-center)
                if not digits:
                    raw = float(center) if math.isfinite(center) else None
                    if raw is None or abs(raw-float(threshold)) <= self.refinement_trigger_mm:
                        continue
                # Compare to the exact rational threshold, including nonintegral caller values.
                low_fraction, high_fraction = Fraction(lo), Fraction(hi)
                verdict = None
                if low_fraction >= threshold if inclusive else low_fraction > threshold:
                    verdict = True
                elif high_fraction < threshold if inclusive else high_fraction <= threshold:
                    verdict = False
                if verdict is not None:
                    bound = float(error)
                    if error and math.isfinite(bound):
                        bound = math.nextafter(bound, math.inf)
                    return ProjectedPredicateResult(raw,str(center) if digits else None,
                        bound if math.isfinite(bound) else None,"refined" if digits else "float-certified",digits,verdict)
            except (ArithmeticError, ValueError, OverflowError):
                continue
        return ProjectedPredicateResult(raw,None,None,"indeterminate",self.precisions[-1] if self.precisions else 0,None)


DEFAULT_PROJECTION_NUMERIC_POLICY = SupportProjectionNumericPolicy()


def certified_compare(value: ProjectionExpression, threshold=0, *, inclusive=True) -> ProjectedPredicateResult:
    result = DEFAULT_PROJECTION_NUMERIC_POLICY.compare(value, threshold, inclusive=inclusive)
    if result.verdict is None:
        raise ProjectionNumericUnresolved(result)
    return result


@lru_cache(maxsize=32768)
def compare_projected_spacing(first: ProjectionExpression, second: ProjectionExpression) -> ProjectedPredicateResult:
    return certified_compare(absolute(first-second),500)


def classify_projected_overlap(lower: ProjectionExpression, upper: ProjectionExpression) -> ProjectedPredicateResult:
    return certified_compare(upper-lower,0,inclusive=False)
