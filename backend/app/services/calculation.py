"""Deterministic, pure CO/PO attainment calculations.

Formulas mirror ``1BCS302-OOPJ.xlsx`` as documented in
``docs/PROJECT_REQUIREMENTS.md`` §15 and ``docs/PRD_FORMULAS.md``.
This module intentionally has no FastAPI, SQLAlchemy, workbook, or I/O
dependency: every configurable value (level bands, target, weights, schemas)
is supplied by the caller, so results are reproducible and easy to unit test.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_UP, localcontext
from typing import NamedTuple

__all__ = [
    "CIE_I_SCHEMA",
    "CIE_II_SCHEMA",
    "CIE_III_SCHEMA",
    "DEFAULT_LEVEL_THRESHOLDS",
    "FormativeAttainment",
    "IndirectAttainment",
    "LevelThresholds",
    "PoAttainment",
    "StudentCoPercent",
    "SummativeAttainment",
    "cie_total",
    "direct_co_attainment",
    "final_co_attainment",
    "formative_attainment",
    "indirect_attainment_from_counts",
    "level_from_percent",
    "po_attainment",
    "po_contribution",
    "roundup2",
    "student_co_percent",
    "summative_attainment",
]

_TWO_PLACES = Decimal("0.01")
_HUNDRED = Decimal("100")
_THREE = Decimal("3")


def _decimal(value: object, label: str) -> Decimal:
    """Convert a caller-supplied scalar to a finite Decimal or fail clearly."""
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a finite number") from exc
    if not number.is_finite():
        raise ValueError(f"{label} must be a finite number")
    return number


def _roundup(number: Decimal) -> Decimal:
    """Excel ROUNDUP(number, 2) for a Decimal value."""
    with localcontext() as ctx:
        ctx.prec = max(28, len(number.as_tuple().digits) + 2)
        return number.quantize(_TWO_PLACES, rounding=ROUND_UP)


def _roundup_decimal(number: Decimal) -> float:
    """Excel ROUNDUP(number, 2) for a Decimal value, returned as float."""
    return float(_roundup(number))


@dataclass(frozen=True, slots=True)
class LevelThresholds:
    """Configurable level bands in percent (workbook ``AX1``/``AX2``/``AX3``)."""

    level_1_min_pct: float = 50.0
    level_2_min_pct: float = 60.0
    level_3_min_pct: float = 70.0

    def __post_init__(self) -> None:
        first = _decimal(self.level_1_min_pct, "level_1_min_pct")
        second = _decimal(self.level_2_min_pct, "level_2_min_pct")
        third = _decimal(self.level_3_min_pct, "level_3_min_pct")
        if not (0 <= first <= second <= third <= _HUNDRED):
            raise ValueError("level bands must satisfy 0 <= L1 <= L2 <= L3 <= 100")


DEFAULT_LEVEL_THRESHOLDS = LevelThresholds()


class StudentCoPercent(NamedTuple):
    """One student's CO result: rounded percent and attempted max marks."""

    percent: float
    attempted_max: float
    student_id: str | int | None = None


class FormativeAttainment(NamedTuple):
    """Formative result: eligible/achieved counts, class percent, level."""

    eligible_count: int
    achieved_count: int
    percent: float
    level: int


class SummativeAttainment(NamedTuple):
    """Summative result: target marks, class percent, level."""

    target_marks: float
    percent: float
    level: int


class IndirectAttainment(NamedTuple):
    """CES result: unweighted percent and level."""

    percent: float
    level: int


class PoAttainment(NamedTuple):
    """PO result: separately calculated direct/indirect levels and final level."""

    direct: float
    indirect: float
    final: float


def roundup2(value: float) -> float:
    """Return Excel ``ROUNDUP(value, 2)``: round away from zero to 2 decimals.

    ``ROUNDUP`` is not banker's rounding: positive values always round up.
    Negative values are rounded away from zero, matching Excel.
    """
    return _roundup_decimal(_decimal(value, "value"))


def level_from_percent(
    percent: float,
    level_1_min: float,
    level_2_min: float,
    level_3_min: float,
) -> int:
    """Map a percentage to level 0-3 using caller-supplied band minima.

    ``< L1 -> 0``, ``>= L3 -> 3``, ``>= L2 -> 2``, otherwise ``1``.
    """
    value = _decimal(percent, "percent")
    if value < _decimal(level_1_min, "level_1_min"):
        return 0
    if value >= _decimal(level_3_min, "level_3_min"):
        return 3
    if value >= _decimal(level_2_min, "level_2_min"):
        return 2
    return 1


def _level(percent: float, thresholds: LevelThresholds) -> int:
    return level_from_percent(
        percent,
        thresholds.level_1_min_pct,
        thresholds.level_2_min_pct,
        thresholds.level_3_min_pct,
    )


# Box groups are zero-based indices into a row of question marks. Each inner
# pair is one question's boxes; the greater sum wins (best-of Q1/Q2 etc.).
CIE_I_SCHEMA: dict[str, list[list[list[int]]]] = {
    "groups": [[[0, 1, 2], [3, 4, 5]], [[6, 7, 8], [9, 10, 11]]]
}
CIE_II_SCHEMA: dict[str, list[list[list[int]]]] = {
    "groups": [[[0, 1], [2, 3]], [[4, 5], [6, 7, 8]]]
}
CIE_III_SCHEMA: dict[str, list[list[list[int]]]] = {
    "groups": [[[0, 1], [2, 3]], [[4, 5], [6, 7]]]
}


def cie_total(question_marks: list[float], schema: Mapping[str, object]) -> float:
    """Sum the best alternative of each question group in a CIE schema.

    ``schema["groups"]`` is a sequence of groups; each group is a sequence of
    alternatives; each alternative is a sequence of mark indices to sum.
    This covers CIE-I, CIE-II and CIE-III without hard-coded cell positions.
    Missing or out-of-range inputs raise ``ValueError`` (never silently zero).
    """
    if not isinstance(schema, Mapping) or "groups" not in schema:
        raise ValueError("schema must be a mapping with a 'groups' key")
    groups = schema["groups"]
    if not isinstance(groups, Sequence) or isinstance(groups, (str, bytes)) or not groups:
        raise ValueError("schema['groups'] must be a non-empty sequence of groups")

    total = Decimal(0)
    for group_no, group in enumerate(groups):
        if not isinstance(group, Sequence) or isinstance(group, (str, bytes)) or not group:
            raise ValueError(f"schema group {group_no} must be a non-empty sequence")
        best: Decimal | None = None
        for alt_no, alternative in enumerate(group):
            if (
                not isinstance(alternative, Sequence)
                or isinstance(alternative, (str, bytes))
                or not alternative
            ):
                raise ValueError(
                    f"schema group {group_no}, alternative {alt_no} must be non-empty"
                )
            subtotal = Decimal(0)
            for index in alternative:
                if isinstance(index, bool) or not isinstance(index, int):
                    raise ValueError("schema indices must be integers")
                if not 0 <= index < len(question_marks):
                    raise ValueError(
                        f"schema index {index} is out of range for {len(question_marks)} marks"
                    )
                subtotal += _decimal(question_marks[index], f"question_marks[{index}]")
            if best is None or subtotal > best:
                best = subtotal
        total += best  # type: ignore[operator]  # best is set for a non-empty group
    return float(total)


def student_co_percent(obtained: float, attempted_max: float) -> float:
    """Return ``ROUNDUP(obtained / attempted_max * 100, 2)``; zero max -> 0."""
    max_marks = _decimal(attempted_max, "attempted_max")
    if max_marks == 0:
        return 0.0
    marks = _decimal(obtained, "obtained")
    return _roundup_decimal(marks / max_marks * _HUNDRED)


def formative_attainment(
    students: list[StudentCoPercent],
    target_pct: float,
    thresholds: LevelThresholds = DEFAULT_LEVEL_THRESHOLDS,
) -> FormativeAttainment:
    """Class formative attainment from per-student CO percentages.

    Eligible students attempted at least one question for the CO; achieved
    students have ``percent >= target_pct``. The class percent is intentionally
    unrounded, matching ``IA!AX10``; only the level bands are applied.
    """
    target = _decimal(target_pct, "target_pct")
    eligible = 0
    achieved = 0
    for student in students:
        if _decimal(student.attempted_max, "attempted_max") <= 0:
            continue
        eligible += 1
        if _decimal(student.percent, "student percent") >= target:
            achieved += 1
    percent = float(Decimal(achieved) / Decimal(eligible) * _HUNDRED) if eligible else 0.0
    return FormativeAttainment(eligible, achieved, percent, _level(percent, thresholds))


def summative_attainment(
    see_marks: list[float],
    summative_max_marks: float,
    target_pct: float,
    thresholds: LevelThresholds = DEFAULT_LEVEL_THRESHOLDS,
) -> SummativeAttainment:
    """Summative attainment using ``target_pct`` of the SEE maximum.

    Mirrors ``IA!AU10``/``AU11``/``AU12``: target marks are a percentage of the
    exam maximum, the class percent is the share of SEE marks at or above it,
    and that percent is mapped through the configured level bands.
    """
    target_marks = (
        _decimal(target_pct, "target_pct") / _HUNDRED
        * _decimal(summative_max_marks, "summative_max_marks")
    )
    if see_marks:
        achieved = sum(
            1 for mark in see_marks if _decimal(mark, "see_marks") >= target_marks
        )
        percent = float(Decimal(achieved) / Decimal(len(see_marks)) * _HUNDRED)
    else:
        percent = 0.0
    return SummativeAttainment(float(target_marks), percent, _level(percent, thresholds))


def indirect_attainment_from_counts(
    counts: list[dict[str, int]],
    student_count: int,
    thresholds: LevelThresholds = DEFAULT_LEVEL_THRESHOLDS,
) -> IndirectAttainment:
    """Workbook-default CES attainment: sum all rating counts, no weighting.

    ``SUM(B10:B14)/$B$7*100``. A zero student count yields 0 percent/level 0.
    """
    total = Decimal(0)
    for row_no, ratings in enumerate(counts):
        for key, value in ratings.items():
            total += _decimal(value, f"counts[{row_no}][{key}]")
    students = _decimal(student_count, "student_count")
    percent = float(total / students * _HUNDRED) if students > 0 else 0.0
    return IndirectAttainment(percent, _level(percent, thresholds))


def direct_co_attainment(
    formative_level: float,
    summative_level: float,
    formative_weight_pct: float,
    summative_weight_pct: float,
) -> float:
    """Weighted direct CO level: ``summative% * C + formative% * B`` (workbook D)."""
    return float(
        _decimal(summative_weight_pct, "summative_weight_pct") / _HUNDRED
        * _decimal(summative_level, "summative_level")
        + _decimal(formative_weight_pct, "formative_weight_pct") / _HUNDRED
        * _decimal(formative_level, "formative_level")
    )


def final_co_attainment(
    direct_level: float,
    indirect_level: float,
    direct_weight_pct: float,
    indirect_weight_pct: float,
) -> float:
    """Final CO level: ``ROUNDUP(direct% * D + indirect% * E, 2)`` (workbook F)."""
    weighted = (
        _decimal(direct_weight_pct, "direct_weight_pct") / _HUNDRED
        * _decimal(direct_level, "direct_level")
        + _decimal(indirect_weight_pct, "indirect_weight_pct") / _HUNDRED
        * _decimal(indirect_level, "indirect_level")
    )
    return _roundup_decimal(weighted)


def po_contribution(co_level: float, mapping_level: float) -> float:
    """``ROUNDUP(CO attainment level * CO-PO mapping level / 3, 2)``."""
    contribution = (
        _decimal(co_level, "co_level") * _decimal(mapping_level, "mapping_level") / _THREE
    )
    return _roundup_decimal(contribution)


def _sequence(value: object) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def _resolve_mapping_levels(
    mappings: object,
    mapping_levels: object,
    co_count: int,
) -> tuple[list[object], Decimal | None]:
    """Resolve per-CO mapping levels and an optional explicit mapping average."""
    if not _sequence(mappings):
        raise ValueError("mappings must be a sequence of per-CO levels or a CO x PO matrix")
    rows = list(mappings)
    if rows and all(_sequence(row) for row in rows):
        # Matrix: select one PO column by index, or accept explicit per-CO levels.
        if isinstance(mapping_levels, int) and not isinstance(mapping_levels, bool):
            column = mapping_levels
            if not 0 <= column < len(rows[0]):
                raise ValueError("mapping_levels PO column index is out of range")
            levels: list[object] = [row[column] for row in rows]
        elif _sequence(mapping_levels):
            levels = list(mapping_levels)
        else:
            raise ValueError(
                "mapping_levels must be a PO column index or per-CO levels for a matrix"
            )
        override = None
    elif mapping_levels is None:
        levels = rows
        override = None
    elif _sequence(mapping_levels):
        levels = list(mapping_levels)
        override = None
    elif isinstance(mapping_levels, (int, float)) and not isinstance(mapping_levels, bool):
        # Scalar mapping average (workbook B15) supplied directly by the caller.
        levels = rows
        override = _decimal(mapping_levels, "mapping_levels")
    else:
        raise ValueError("mapping_levels must be per-CO levels, a PO index, or None")

    if len(levels) != co_count:
        raise ValueError(
            f"expected {co_count} mapping levels for {co_count} COs, got {len(levels)}"
        )
    return levels, override


def _po_branch(
    co_levels: list[float],
    mapping_levels: list[object],
    mapping_average: Decimal,
) -> float:
    total_mapping = sum((_decimal(level, "mapping_level") for level in mapping_levels), Decimal(0))
    contributions = [
        _roundup(
            _decimal(co_level, "co_level") * _decimal(mapping_level, "mapping_level") / _THREE
        )
        for co_level, mapping_level in zip(co_levels, mapping_levels)
    ]
    if total_mapping <= 0:
        return 0.0
    normalized_percent = sum(contributions, Decimal(0)) / total_mapping * _HUNDRED
    return _roundup_decimal(
        normalized_percent * _decimal(mapping_average, "mapping_average") / _HUNDRED
    )


def po_attainment(
    co_direct_levels: list[float],
    co_indirect_levels: list[float],
    mappings: list[int] | list[list[int]],
    mapping_levels: list[int] | int | float | None = None,
    *,
    direct_weight_pct: float = 90.0,
    indirect_weight_pct: float = 10.0,
) -> PoAttainment:
    """PO attainment from CO direct/indirect levels, kept separate then combined.

    ``mappings`` holds per-CO mapping levels (workbook ``B9:B14``); a CO x PO
    matrix is also accepted, in which case ``mapping_levels`` selects the PO
    column by index. ``mapping_levels`` may instead supply the per-CO levels
    explicitly, or a scalar mapping average (``B15``). When omitted, the
    mapping average is ``ROUNDUP(AVERAGE(per-CO levels), 2)``.

    Direct and indirect PO values follow the workbook aggregation
    (``SUM(contributions)/SUM(mappings)*100 * avg_mapping/100``) and are then
    combined with the caller-supplied weights (90/10 by default). Unlike the
    CO sheet, this does not use the final CO level.
    """
    if len(co_direct_levels) != len(co_indirect_levels):
        raise ValueError("co_direct_levels and co_indirect_levels must have equal length")
    levels, override = _resolve_mapping_levels(mappings, mapping_levels, len(co_direct_levels))
    if override is None:
        mapping_average = _roundup_decimal(
            sum((_decimal(level, "mapping_level") for level in levels), Decimal(0))
            / Decimal(len(levels))
        )
    else:
        mapping_average = _roundup_decimal(override)

    direct = _po_branch(co_direct_levels, levels, mapping_average)
    indirect = _po_branch(co_indirect_levels, levels, mapping_average)
    weighted = (
        _decimal(direct_weight_pct, "direct_weight_pct") / _HUNDRED * _decimal(direct, "direct")
        + _decimal(indirect_weight_pct, "indirect_weight_pct") / _HUNDRED
        * _decimal(indirect, "indirect")
    )
    return PoAttainment(direct, indirect, _roundup_decimal(weighted))
