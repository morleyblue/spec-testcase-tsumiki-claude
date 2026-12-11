"""導出結果（DerivationResult）を PRD 5.4 の体裁の Markdown 文字列にする。

models だけに依存する。改行は LF 固定（os.linesep を使わない）。
"""

from testcase_generator.models import CaseRow, DerivationResult

HEADER = "| ID | 観点 | 事前条件 | 入力 | 期待結果 | 優先度 |"
SEPARATOR = "|----|------|----------|------|----------|--------|"
ISSUES_HEADING = "**要確認事項**"


# 🔵 Intent: FR-021 TC- ＋3桁ゼロ埋めの連番。1000件以上は桁が増えるだけにする。
def format_case_id(index: int) -> str:
    return f"TC-{index:03d}"


# 🟡 Intent: FR-021/111 表をヘッダ・区切り・行の list で返す。
#    0件ならヘッダと区切りだけ。
#    セル内の「|」はエスケープしない（MVP の範囲外。dev-impl 007 で確定）。
def render_table(cases: list[CaseRow]) -> list[str]:
    rows = [
        f"| {format_case_id(index)} | {case.viewpoint.value} | {case.precondition}"
        f" | {case.input} | {case.expected} | {case.priority.value} |"
        for index, case in enumerate(cases, start=1)
    ]
    return [HEADER, SEPARATOR, *rows]


# 🔵 Intent: FR-022/112 1行目から表。要確認があれば空行1つ・見出し・箇条書きを続け、
#    なければ表で終える。全体は改行1つで終わる。
def render(result: DerivationResult) -> str:
    lines = render_table(result.cases)
    if result.issues:
        lines += ["", ISSUES_HEADING, *(f"- {issue}" for issue in result.issues)]
    return "\n".join(lines) + "\n"
