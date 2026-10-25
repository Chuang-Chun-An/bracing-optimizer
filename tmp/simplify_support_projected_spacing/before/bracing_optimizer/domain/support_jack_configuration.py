"""Pure count/region contract; targets describe a multiset, not Jack IDs."""

from __future__ import annotations

from collections.abc import Sequence


SUPPORTED_JACK_COUNTS = (1, 2)
DEFAULT_JACK_COUNT = 1
DEFAULT_TARGET_JACK_REGIONS = (2,)


def canonical_jack_regions(
    jack_count: int,
    target_regions: Sequence[int],
    *,
    require_canonical: bool = False,
) -> tuple[int, ...]:
    """Validate a complete configuration, retaining repeated region targets.

    Drafts may request canonicalization. Storage boundaries must instead
    require that the supplied sequence is already canonical.
    """

    if type(jack_count) is not int or jack_count not in SUPPORTED_JACK_COUNTS:
        raise ValueError("JackCount 必須是整數 1 或 2，不能是布林值。")
    if not isinstance(target_regions, Sequence) or isinstance(
        target_regions, (str, bytes)
    ):
        raise ValueError("TargetJackRegions 必須是完整的目標區域陣列。")
    if len(target_regions) != jack_count:
        raise ValueError("TargetJackRegions 的個數必須等於 JackCount。")
    if any(type(region) is not int or region <= 0 for region in target_regions):
        raise ValueError("TargetJackRegions 必須只包含正整數，不能是布林值。")
    canonical = tuple(sorted(target_regions))
    if require_canonical and tuple(target_regions) != canonical:
        raise ValueError("TargetJackRegions 必須已依區域編號非遞減排序。")
    return canonical
