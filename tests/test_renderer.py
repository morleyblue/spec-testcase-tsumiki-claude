from testcase_generator.models import CaseKind, CaseRow, DerivationResult
from testcase_generator.renderer import (
    HEADER,
    SEPARATOR,
    format_case_id,
    render,
    render_table,
)

CASE_1 = CaseRow(
    CaseKind.FIELD_NORMAL,
    "パスワードに正常値を入力済み",
    "メールアドレス = user@example.com",
    "入力エラーにならない",
)
CASE_2 = CaseRow(
    CaseKind.BOUNDARY,
    "パスワードに正常値を入力済み",
    "メールアドレス = メール形式で100文字",
    "入力エラーにならない",
)
ROW_1 = (
    "| TC-001 | 正常系 | パスワードに正常値を入力済み | "
    "メールアドレス = user@example.com | 入力エラーにならない | 中 |"
)
ROW_2 = (
    "| TC-002 | 境界値 | パスワードに正常値を入力済み | "
    "メールアドレス = メール形式で100文字 | 入力エラーにならない | 高 |"
)


def test_format_case_id_pads_to_three_digits():
    assert format_case_id(1) == "TC-001"
    assert format_case_id(10) == "TC-010"
    assert format_case_id(123) == "TC-123"


def test_render_table_numbers_rows_from_one():
    assert render_table([CASE_1, CASE_2]) == [HEADER, SEPARATOR, ROW_1, ROW_2]


def test_render_with_cases_and_issue():
    result = DerivationResult([CASE_1, CASE_2], ["文言"])
    assert render(result) == (
        f"{HEADER}\n{SEPARATOR}\n{ROW_1}\n{ROW_2}\n\n**要確認事項**\n- 文言\n"
    )


def test_render_without_issues_ends_with_table():
    output = render(DerivationResult([CASE_1], []))
    assert "**要確認事項**" not in output
    assert output == f"{HEADER}\n{SEPARATOR}\n{ROW_1}\n"


def test_render_empty_result_is_header_only():
    assert render(DerivationResult([], [])) == f"{HEADER}\n{SEPARATOR}\n"


def test_render_no_cases_with_issues():
    assert render(DerivationResult([], ["a", "b"])) == (
        f"{HEADER}\n{SEPARATOR}\n\n**要確認事項**\n- a\n- b\n"
    )


def test_render_has_no_trailing_blank_line():
    for result in (
        DerivationResult([CASE_1], ["a"]),
        DerivationResult([CASE_1], []),
        DerivationResult([], []),
    ):
        output = render(result)
        assert output.endswith("\n")
        assert not output.endswith("\n\n")
