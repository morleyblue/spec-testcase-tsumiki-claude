import dataclasses

import pytest

from testcase_generator.errors import SpecReadError, TestcaseGeneratorError
from testcase_generator.models import (
    CASE_KIND_TABLE,
    CaseKind,
    CaseRow,
    Constraint,
    ConstraintKind,
    Field,
    Priority,
    Viewpoint,
)


@pytest.mark.parametrize(
    ("kind", "viewpoint", "priority"),
    [
        (CaseKind.FIELD_NORMAL, "正常系", "中"),
        (CaseKind.BOUNDARY, "境界値", "高"),
        (CaseKind.REQUIRED_MISSING, "異常系", "高"),
        (CaseKind.INVALID_FORMAT, "異常系", "中"),
        (CaseKind.RULE_SATISFIED, "正常系", "中"),
        (CaseKind.RULE_UNSATISFIED, "異常系", "中"),
        (CaseKind.RULE_CONFIRM, "正常系", "中"),
    ],
)
def test_case_kind_table_maps_kind_to_viewpoint_and_priority(kind, viewpoint, priority):
    assert CASE_KIND_TABLE[kind] == (Viewpoint(viewpoint), Priority(priority))


def test_case_kind_table_covers_all_kinds():
    assert set(CASE_KIND_TABLE) == set(CaseKind)


def test_case_row_derives_viewpoint_and_priority_from_kind():
    row = CaseRow(
        kind=CaseKind.BOUNDARY,
        precondition="なし",
        input="パスワード: 7文字",
        expected="エラー",
    )
    assert row.viewpoint.value == "境界値"
    assert row.priority.value == "高"


@pytest.mark.parametrize(
    ("constraint", "label"),
    [
        (Constraint(ConstraintKind.REQUIRED), "必須"),
        (Constraint(ConstraintKind.EMAIL), "メール形式"),
        (Constraint(ConstraintKind.MIN_LENGTH, 8), "8文字以上"),
        (Constraint(ConstraintKind.MAX_LENGTH, 64), "最大64文字"),
    ],
)
def test_constraint_label(constraint, label):
    assert constraint.label == label


def test_spec_read_error_is_testcase_generator_error():
    e = SpecReadError("x.md")
    assert isinstance(e, TestcaseGeneratorError)
    assert str(e) == "仕様メモを読み込めません: x.md"


def test_dataclass_is_frozen():
    field = Field(name="メールアドレス", constraints=[], line=3)
    with pytest.raises(dataclasses.FrozenInstanceError):
        field.name = "パスワード"
