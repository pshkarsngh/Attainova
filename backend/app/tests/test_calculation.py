"""Workbook-parity tests for the pure calculation engine (no workbook/DB needed)."""

import pytest

from app.services.calculation import (
    CIE_I_SCHEMA,
    CIE_II_SCHEMA,
    CIE_III_SCHEMA,
    DEFAULT_LEVEL_THRESHOLDS,
    LevelThresholds,
    StudentCoPercent,
    cie_total,
    direct_co_attainment,
    final_co_attainment,
    formative_attainment,
    indirect_attainment_from_counts,
    level_from_percent,
    po_attainment,
    po_contribution,
    roundup2,
    student_co_percent,
    summative_attainment,
)


def test_roundup2_matches_excel_roundup():
    assert roundup2(1.001) == 1.01
    assert roundup2(1.0) == 1.0
    assert roundup2(1.004) == 1.01
    assert roundup2(2.675) == 2.68
    assert roundup2(0.0) == 0.0
    assert roundup2(0.1 + 0.2) == 0.31  # 0.30000000000000004 rounds up
    assert roundup2(-1.001) == -1.01  # Excel rounds away from zero


def test_level_from_percent_uses_supplied_config_thresholds():
    config = LevelThresholds(level_1_min_pct=40, level_2_min_pct=65, level_3_min_pct=85)
    values = (39.99, 40, 64.99, 65, 84.99, 85, 100)
    assert [
        level_from_percent(
            value,
            config.level_1_min_pct,
            config.level_2_min_pct,
            config.level_3_min_pct,
        )
        for value in values
    ] == [0, 1, 1, 2, 2, 3, 3]

    # Workbook defaults are data, not literals embedded in the function.
    default = DEFAULT_LEVEL_THRESHOLDS
    assert (default.level_1_min_pct, default.level_2_min_pct, default.level_3_min_pct) == (
        50,
        60,
        70,
    )
    assert level_from_percent(60, 50, 60, 70) == 2
    with pytest.raises(ValueError):
        LevelThresholds(70, 60, 50)


def test_cie_i_total_is_best_of_triplets():
    marks = [1, 2, 3, 4, 5, 6, 2, 2, 2, 3, 3, 3]
    assert cie_total(marks, CIE_I_SCHEMA) == 24.0  # max(6, 15) + max(6, 9)


def test_cie_ii_total_is_best_of_two_and_three_box_groups():
    marks = [1, 2, 3, 4, 2, 2, 1, 1, 1]
    assert cie_total(marks, CIE_II_SCHEMA) == 11.0  # max(3, 7) + max(4, 3)


def test_cie_iii_total_is_best_of_two_box_groups():
    marks = [5, 3, 4, 2, 6, 1, 2, 2]
    assert cie_total(marks, CIE_III_SCHEMA) == 15.0  # max(8, 6) + max(7, 4)
    assert cie_total([1, 5, 2, 3], {"groups": [[[0], [1]], [[2], [3]]]}) == 8.0


def test_cie_total_rejects_missing_or_out_of_range_schema_inputs():
    with pytest.raises(ValueError):
        cie_total([1, 2], {})
    with pytest.raises(ValueError):
        cie_total([1, 2], {"groups": [[[0], [5]]]})
    with pytest.raises(ValueError):
        cie_total([1, 2], {"groups": [[[]]]})


def test_student_co_percent_zero_max_returns_zero():
    assert student_co_percent(0, 0) == 0.0
    assert student_co_percent(7, 0) == 0.0
    assert student_co_percent(7, 9) == 77.78
    assert student_co_percent(50, 50) == 100.0


def test_formative_attainment_counts_eligible_and_achieved():
    students = [
        StudentCoPercent(60, 10),  # achieved (target reached exactly)
        StudentCoPercent(70, 10),  # achieved
        StudentCoPercent(80, 10),  # achieved
        StudentCoPercent(59.99, 10),  # eligible, not achieved
        StudentCoPercent(100, 0),  # not attempted -> excluded
    ]
    result = formative_attainment(students, 60)
    assert result == (4, 3, 75.0, 3)
    assert (result.eligible_count, result.achieved_count, result.percent, result.level) == (
        4,
        3,
        75.0,
        3,
    )

    strict = LevelThresholds(level_1_min_pct=40, level_2_min_pct=80, level_3_min_pct=90)
    assert formative_attainment(students, 60, strict).level == 1
    assert formative_attainment([StudentCoPercent(90, 0)], 60) == (0, 0, 0.0, 0)


def test_summative_attainment_uses_target_marks_and_level_bands():
    result = summative_attainment([30, 40, 29, 10], 50, 60)
    assert result.target_marks == 30.0  # 60% of 50
    assert result.percent == 50.0  # 2 of 4 at or above 30
    assert result.level == 1

    assert summative_attainment([30, 40, 30, 10], 50, 60).percent == 75.0
    strict = LevelThresholds(level_1_min_pct=40, level_2_min_pct=80, level_3_min_pct=90)
    assert summative_attainment([30, 40, 30, 10], 50, 60, strict).level == 1
    assert summative_attainment([], 50, 60) == (30.0, 0.0, 0)


def test_indirect_attainment_sums_all_counts_without_weighting():
    counts = [{"excellent": 30, "good": 20}, {"excellent": 10, "good": 5}]
    result = indirect_attainment_from_counts(counts, 100)
    assert result == (65.0, 2)  # (30+20+10+5)/100*100, level 2 at default bands

    strict = LevelThresholds(level_1_min_pct=40, level_2_min_pct=70, level_3_min_pct=80)
    assert indirect_attainment_from_counts(counts, 100, strict).level == 1
    assert indirect_attainment_from_counts(counts, 0) == (0.0, 0)


def test_direct_and_final_co_attainment_weighted_formulas():
    assert direct_co_attainment(2, 3, 50, 50) == 2.5
    assert direct_co_attainment(2, 3, 40, 60) == 2.6
    assert final_co_attainment(2.5, 3, 90, 10) == 2.55
    assert final_co_attainment(2.555, 1, 90, 10) == 2.4  # 2.3995 rounds up


def test_po_contribution_uses_mapping_over_three_with_roundup():
    assert po_contribution(3, 2) == 2.0
    assert po_contribution(2.5, 3) == 2.5
    assert po_contribution(2.5, 2) == 1.67
    assert po_contribution(0, 3) == 0.0


def test_po_attainment_aggregates_direct_and_indirect_separately():
    co_direct = [2.5, 3.0, 2.0, 1.0, 3.0, 2.0]
    co_indirect = [3.0, 2.0, 1.0, 0.0, 3.0, 2.0]
    mappings = [3, 2, 3, 1, 2, 2]  # sum 13, rounded average 2.17

    # Direct: contributions sum 10.18 -> 10.18/13*100*2.17/100 = 1.70.
    # Indirect: contributions sum 8.68 -> 8.68/13*100*2.17/100 = 1.45.
    # Final: ROUNDUP(0.9*1.70 + 0.1*1.45, 2) = 1.68.
    expected = (1.7, 1.45, 1.68)
    assert po_attainment(co_direct, co_indirect, mappings) == expected

    matrix = [[3, 1], [2, 2], [3, 3], [1, 0], [2, 1], [2, 2]]
    assert po_attainment(co_direct, co_indirect, matrix, 0) == expected
    assert po_attainment(co_direct, co_indirect, [0] * 6, mappings) == expected
    assert po_attainment(co_direct, co_indirect, mappings, direct_weight_pct=80, indirect_weight_pct=20) == (
        1.7,
        1.45,
        1.65,
    )


def test_po_attainment_with_zero_mapping_or_mismatched_lengths():
    assert po_attainment([2, 3], [2, 3], [0, 0], [0, 0]) == (0.0, 0.0, 0.0)
    with pytest.raises(ValueError):
        po_attainment([2, 3], [2], [1, 1])
    with pytest.raises(ValueError):
        po_attainment([2, 3], [2, 3], [1])
