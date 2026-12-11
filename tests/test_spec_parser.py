from pathlib import Path

import pytest

from testcase_generator.models import (
    Constraint,
    ConstraintKind,
    ErrorEntry,
    Field,
    Issue,
    Rule,
)
from testcase_generator.spec_parser import (
    is_conditional_rule,
    parse_constraint,
    parse_error_line,
    parse_field_line,
    parse_spec,
)

SAMPLE = Path(__file__).parent.parent / "examples" / "spec_sample.md"

ALL_HEADINGS = """\
# 仕様メモ：ログイン機能
## 入力項目と制約
## 処理ルール
## 例外・エラー
"""


REQUIRED = Constraint(ConstraintKind.REQUIRED)
EMAIL = Constraint(ConstraintKind.EMAIL)


def issue_texts(text: str) -> list[str]:
    return [issue.text for issue in parse_spec(text).issues]


def test_sample_feature_name_and_only_note_issue():
    spec = parse_spec(SAMPLE.read_text(encoding="utf-8"))
    assert spec.feature_name == "ログイン機能"
    assert spec.issues == [
        Issue(15, "失敗が何回続いたらロックするかは未定（要確認にしたい例）")
    ]


def test_note_line_in_rules_section_is_issue():
    text = ALL_HEADINGS.replace(
        "## 処理ルール\n", "## 処理ルール\n- ※ロック回数は未定\n"
    )
    assert parse_spec(text).issues == [Issue(4, "ロック回数は未定")]


def test_note_line_outside_sections_is_issue():
    text = "※全体の前提は未定\n" + ALL_HEADINGS
    assert parse_spec(text).issues == [Issue(1, "全体の前提は未定")]


def test_missing_feature_heading():
    text = ALL_HEADINGS.replace("# 仕様メモ：ログイン機能\n", "")
    spec = parse_spec(text)
    assert spec.feature_name is None
    assert spec.issues[-1] == Issue(None, "見出し・節がない：# 仕様メモ：")


def test_empty_text_reports_all_missing_in_order():
    assert parse_spec("").issues == [
        Issue(None, "見出し・節がない：# 仕様メモ："),
        Issue(None, "見出し・節がない：## 入力項目と制約"),
        Issue(None, "見出し・節がない：## 処理ルール"),
        Issue(None, "見出し・節がない：## 例外・エラー"),
    ]


def test_unknown_section_reported_once_and_its_lines_ignored():
    text = ALL_HEADINGS + "## 備考\n- 補足1\n- ※未知の節の※行も無視する\n"
    assert issue_texts(text) == ["解釈しない節（5行目）：## 備考"]


def test_line_before_any_heading_is_format_error_and_blank_is_skipped():
    text = "メモです\n\n" + ALL_HEADINGS
    assert issue_texts(text) == ["書式に合わない行（1行目）：メモです"]


def test_hash_heading_ends_section():
    text = ALL_HEADINGS + "# その他\n- 続きの行\n"
    assert issue_texts(text) == [
        "書式に合わない行（5行目）：# その他",
        "書式に合わない行（6行目）：- 続きの行",
    ]


def test_second_feature_heading_is_format_error():
    text = ALL_HEADINGS + "# 仕様メモ：別機能\n"
    spec = parse_spec(text)
    assert spec.feature_name == "ログイン機能"
    assert spec.issues == [Issue(5, "書式に合わない行（5行目）：# 仕様メモ：別機能")]


def test_issues_with_line_come_first_in_line_order_then_missing():
    text = "メモです\n## 備考\n## 処理ルール\n- ※未定A\n"
    assert parse_spec(text).issues == [
        Issue(1, "書式に合わない行（1行目）：メモです"),
        Issue(2, "解釈しない節（2行目）：## 備考"),
        Issue(4, "未定A"),
        Issue(None, "見出し・節がない：# 仕様メモ："),
        Issue(None, "見出し・節がない：## 入力項目と制約"),
        Issue(None, "見出し・節がない：## 例外・エラー"),
    ]


# --- 003: 節の中身の解析 ---


def test_sample_fields():
    spec = parse_spec(SAMPLE.read_text(encoding="utf-8"))
    assert spec.fields == [
        Field(
            "メールアドレス",
            [REQUIRED, EMAIL, Constraint(ConstraintKind.MAX_LENGTH, 100)],
            line=4,
        ),
        Field(
            "パスワード",
            [
                REQUIRED,
                Constraint(ConstraintKind.MIN_LENGTH, 8),
                Constraint(ConstraintKind.MAX_LENGTH, 64),
            ],
            line=5,
        ),
    ]


def test_sample_rules_and_errors():
    spec = parse_spec(SAMPLE.read_text(encoding="utf-8"))
    assert spec.rules == [
        Rule("登録済みのメールアドレスとパスワードが一致したらログイン成功", True, 8),
        Rule("パスワードは画面に表示しない", False, 9),
    ]
    assert spec.errors == [
        ErrorEntry("メールアドレス未入力", "メールアドレスを入力してください", 12),
        ErrorEntry("パスワード未入力", "パスワードを入力してください", 13),
        ErrorEntry(
            "一致するユーザーがいない",
            "メールアドレスまたはパスワードが正しくありません",
            14,
        ),
    ]


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("必須", REQUIRED),
        ("メール形式", EMAIL),
        ("8文字以上", Constraint(ConstraintKind.MIN_LENGTH, 8)),
        ("最大100文字", Constraint(ConstraintKind.MAX_LENGTH, 100)),
        ("最大100文字s", None),
        ("８文字以上", None),
        ("任意", None),
    ],
)
def test_parse_constraint(word, expected):
    assert parse_constraint(word) == expected


def test_field_line_with_unknown_word_keeps_readable_constraints():
    field, issues = parse_field_line("メールアドレス：必須、最大100文字s", 4)
    assert field == Field("メールアドレス", [REQUIRED], line=4)
    assert issues == [
        Issue(4, "解釈できない制約語（4行目）：メールアドレスの「最大100文字s」")
    ]


def test_field_line_reports_unknown_words_in_order():
    _, issues = parse_field_line("名前：任意、必須、半角のみ", 7)
    assert [issue.text for issue in issues] == [
        "解釈できない制約語（7行目）：名前の「任意」",
        "解釈できない制約語（7行目）：名前の「半角のみ」",
    ]


def test_field_line_ignores_empty_constraints():
    field, issues = parse_field_line("名前：必須、、メール形式、", 3)
    assert field == Field("名前", [REQUIRED, EMAIL], line=3)
    assert issues == []


def test_field_line_without_constraints_is_field():
    assert parse_field_line("備考欄：", 3) == (Field("備考欄", [], line=3), [])


@pytest.mark.parametrize("body", ["メールアドレス 必須", "：必須"])
def test_field_line_with_bad_shape_returns_nothing(body):
    assert parse_field_line(body, 3) == (None, [])


def test_bad_field_line_becomes_format_error_with_whole_line():
    text = ALL_HEADINGS.replace(
        "## 入力項目と制約\n", "## 入力項目と制約\n- メールアドレス 必須\n"
    )
    spec = parse_spec(text)
    assert spec.fields == []
    assert issue_texts(text) == ["書式に合わない行（3行目）：- メールアドレス 必須"]


def test_unknown_constraint_word_in_spec():
    text = ALL_HEADINGS.replace(
        "## 入力項目と制約\n",
        "## 入力項目と制約\n- メールアドレス：必須、最大100文字s\n",
    )
    assert issue_texts(text) == [
        "解釈できない制約語（3行目）：メールアドレスの「最大100文字s」"
    ]


def test_parse_error_line():
    assert parse_error_line("未入力 → 「入力してください」", 12) == ErrorEntry(
        "未入力", "入力してください", 12
    )
    assert parse_error_line("未入力のとき エラー", 12) is None


def test_bad_error_line_becomes_format_error():
    text = ALL_HEADINGS + "- 未入力のとき エラー\n"
    spec = parse_spec(text)
    assert spec.errors == []
    assert issue_texts(text) == ["書式に合わない行（5行目）：- 未入力のとき エラー"]


def test_rule_section_line_without_dash_is_format_error():
    text = ALL_HEADINGS.replace("## 処理ルール\n", "## 処理ルール\nルールです\n")
    assert parse_spec(text).rules == []
    assert issue_texts(text) == ["書式に合わない行（4行目）：ルールです"]


def test_is_conditional_rule():
    assert is_conditional_rule("一致したらログイン成功") is True
    assert is_conditional_rule("パスワードは画面に表示しない") is False
