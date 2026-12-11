"""解析結果（Spec）からテストケース表の行を導出する。

models だけに依存し、spec_parser は import しない。
"""

from testcase_generator.models import (
    CaseKind,
    CaseRow,
    Constraint,
    ConstraintKind,
    Field,
    Issue,
)

NO_ERROR = "入力エラーにならない"
NO_MESSAGE = "入力エラーになる（メッセージは仕様に記載なし）"

EMAIL_NORMAL_VALUE = "user@example.com"
ANY_VALUE = "任意の値"


# 🔵 Intent: FR-009/203 対象以外の項目を記載順に「・」でつなぐ。他になければ「なし」。
#    同名の項目が2行あっても別の項目として扱えるよう、同一性（is）で対象を除く。
def field_precondition(fields: list[Field], target: Field) -> str:
    others = [field.name for field in fields if field is not target]
    if not others:
        return "なし"
    return f"{'・'.join(others)}に正常値を入力済み"


# 🔵 Intent: 下限・上限を返す。同じ種類が重複したら最初の1つを使い、要確認は出さない
#    （dev-impl 004 のヒアリングで確定）。
def length_bounds(field: Field) -> tuple[int | None, int | None]:
    lower = _first_constraint(field, ConstraintKind.MIN_LENGTH)
    upper = _first_constraint(field, ConstraintKind.MAX_LENGTH)
    return (
        lower.value if lower else None,
        upper.value if upper else None,
    )


# 🔵 Intent: FR-106 下限＞上限なら矛盾（ヒアリングで採用を確定）。
def is_contradictory(field: Field) -> bool:
    lower, upper = length_bounds(field)
    return lower is not None and upper is not None and lower > upper


# 🔵 Intent: FR-010 正常値。メール形式を文字数制約より優先する。
#    下限がなければ1、上限がなければ下限の2倍とみなし、中央値を切り捨てる。
def normal_value(field: Field) -> str:
    if _has(field, ConstraintKind.EMAIL):
        return EMAIL_NORMAL_VALUE
    lower, upper = length_bounds(field)
    if lower is None and upper is None:
        return ANY_VALUE
    low = lower if lower is not None else 1
    high = upper if upper is not None else low * 2
    return f"{(low + high) // 2}文字"


# 🔵 Intent: FR-011〜013, 202, 204, 205, 115 1項目のケースを
#    「正常系 → 境界値 → 必須未入力 → 形式不正」の順で作る。
#    矛盾した項目は境界値だけ作らず、要確認を返す（FR-106/205、ヒアリングで確定）。
def field_cases(
    field: Field, fields: list[Field], required_message: str | None
) -> tuple[list[CaseRow], list[Issue]]:
    precondition = field_precondition(fields, field)

    def row(kind: CaseKind, value: str, expected: str) -> CaseRow:
        return CaseRow(kind, precondition, f"{field.name} = {value}", expected)

    cases = [row(CaseKind.FIELD_NORMAL, normal_value(field), NO_ERROR)]
    issues: list[Issue] = []
    if is_contradictory(field):
        issues.append(_contradiction_issue(field))
    else:
        cases += [
            row(CaseKind.BOUNDARY, value, expected)
            for value, expected in _boundary_values(field)
        ]
    if _has(field, ConstraintKind.REQUIRED):
        expected = (
            f"「{required_message}」が表示される" if required_message else NO_MESSAGE
        )
        cases.append(row(CaseKind.REQUIRED_MISSING, "未入力", expected))
    if _has(field, ConstraintKind.EMAIL):
        cases.append(row(CaseKind.INVALID_FORMAT, "@ を含まない値", NO_MESSAGE))
    return cases, issues


# 🔵 Intent: FR-011/202 下限-1・下限・上限・上限+1 の順に、存在する側だけ作る。
#    下限0でも -1文字 をそのまま作る（ヒアリングで確定。例外ルールを増やさない）。
def _boundary_values(field: Field) -> list[tuple[str, str]]:
    lower, upper = length_bounds(field)
    prefix = "メール形式で" if _has(field, ConstraintKind.EMAIL) else ""
    values: list[tuple[int, str]] = []
    if lower is not None:
        values += [(lower - 1, NO_MESSAGE), (lower, NO_ERROR)]
    if upper is not None:
        values += [(upper, NO_ERROR), (upper + 1, NO_MESSAGE)]
    return [(f"{prefix}{n}文字", expected) for n, expected in values]


# 🔵 Intent: FR-106 の文言。語は Constraint.label、行番号は項目の行。
def _contradiction_issue(field: Field) -> Issue:
    lower = _first_constraint(field, ConstraintKind.MIN_LENGTH)
    upper = _first_constraint(field, ConstraintKind.MAX_LENGTH)
    assert lower is not None and upper is not None
    return Issue(
        field.line,
        f"矛盾した制約（{field.line}行目）：{field.name}の"
        f"「{lower.label}」と「{upper.label}」",
    )


def _first_constraint(field: Field, kind: ConstraintKind) -> Constraint | None:
    return next((c for c in field.constraints if c.kind is kind), None)


def _has(field: Field, kind: ConstraintKind) -> bool:
    return _first_constraint(field, kind) is not None
