from pathlib import Path

from testcase_generator.models import Issue
from testcase_generator.spec_parser import parse_spec

SAMPLE = Path(__file__).parent.parent / "examples" / "spec_sample.md"

ALL_HEADINGS = """\
# 仕様メモ：ログイン機能
## 入力項目と制約
## 処理ルール
## 例外・エラー
"""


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
