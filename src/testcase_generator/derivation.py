"""解析結果（Spec）からテストケース表の行を導出する。

models だけに依存し、spec_parser は import しない。
"""

import re
from dataclasses import dataclass

from testcase_generator.models import (
    CaseKind,
    CaseRow,
    Constraint,
    ConstraintKind,
    DerivationResult,
    ErrorEntry,
    Field,
    Issue,
    Rule,
    Spec,
)

NO_ERROR = "入力エラーにならない"
NO_MESSAGE = "入力エラーになる（メッセージは仕様に記載なし）"

EMAIL_NORMAL_VALUE = "user@example.com"
ANY_VALUE = "任意の値"

REGISTERED_KEYWORD = "登録済み"
MATCH_KEYWORD = "一致"
REGISTERED_PRECONDITION = "ユーザーが登録済み"
NEGATION_PATTERN = re.compile(r"^(.+?)は(.+)しない$")
MISSING_SUFFIX = "未入力"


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


# 🔵 Intent: FR-014 最初の「たら」で (条件部, 結果部) に分ける。
#    「たら」を含むかの判定は解析側（Rule.is_conditional）が済ませている前提。
def split_conditional(text: str) -> tuple[str, str]:
    condition, sep, result = text.partition("たら")
    if not sep:
        raise ValueError(f"「たら」を含まないルールです: {text}")
    return condition, result


# 🟡 Intent: FR-017 文中に出る項目名を出現位置順に返す。同じ位置なら長い名前を優先し、
#    一致した範囲とは重ねない。同じ名前は最初の1回だけ数える（dev-impl 005 で確定）。
def fields_in_text(text: str, fields: list[Field]) -> list[str]:
    names = sorted(
        {field.name for field in fields if field.name}, key=len, reverse=True
    )
    found: list[str] = []
    pos = 0
    while pos < len(text):
        name = next((n for n in names if text.startswith(n, pos)), None)
        if name is None:
            pos += 1
            continue
        if name not in found:
            found.append(name)
        pos += len(name)
    return found


# 🔵 Intent: FR-014〜016, 108, 116, 117 条件付きルールの [成立, 不成立] の2件を作る。
#    「登録済み」は事前条件だけ、「一致」は項目名が1件以上のときだけ入力の形を変える。
def conditional_cases(
    rule: Rule, fields: list[Field], message: str | None
) -> list[CaseRow]:
    condition, result = split_conditional(rule.text)
    precondition = (
        REGISTERED_PRECONDITION if REGISTERED_KEYWORD in condition else "なし"
    )
    names = fields_in_text(condition, fields)
    if MATCH_KEYWORD in condition and names:
        first, *rest = names
        satisfied = "、".join(
            [f"{first} = 登録済みの値"] + [f"{name} = 一致する値" for name in rest]
        )
        unsatisfied = f"{'・'.join(names)} = 一致しない組み合わせ"
    else:
        prefix = f"{'・'.join(names)} = " if names else ""
        satisfied = f"{prefix}条件「{condition}た」を満たす値"
        unsatisfied = f"{prefix}条件「{condition}た」を満たさない値"
    expected = f"「{message}」が表示される" if message else NO_MESSAGE
    return [
        CaseRow(CaseKind.RULE_SATISFIED, precondition, satisfied, result),
        CaseRow(CaseKind.RULE_UNSATISFIED, precondition, unsatisfied, expected),
    ]


# 🔵 Intent: FR-018 文末の「〜は…しない」を「〜が…されない」に言い換える。
#    形が合わなければルール文そのままを返す。
def rephrase_negation(text: str) -> str:
    return NEGATION_PATTERN.sub(r"\1が\2されない", text)


# 🔵 Intent: FR-018 決まりごとの確認ケース。
#    入力は文中に最初に出る項目名（なければ「なし」）。
def confirm_case(rule: Rule, fields: list[Field]) -> CaseRow:
    names = fields_in_text(rule.text, fields)
    input_text = f"{names[0]} = 任意の値を入力" if names else "なし"
    return CaseRow(
        CaseKind.RULE_CONFIRM, "なし", input_text, rephrase_negation(rule.text)
    )


# 🔵 Intent: FR-019 例外・エラー行の対応付け結果。
#    required は引くためだけに使い、出力順は fields・rules の list 順で決める
#    （FR-402）。
@dataclass(frozen=True)
class MessageMapping:
    required: dict[str, str]
    rule_messages: list[str | None]
    unmatched: list[ErrorEntry]


# 🔵 Intent: FR-019/107/113 「<項目名>未入力」は必須の項目へ、残りは条件付きルールへ
#    記載順に1行ずつ。必須がない・項目がない・同じ項目の2行目以降は余り
#    （dev-impl 006 で確定）。余りは行番号順に返す。
def match_messages(
    fields: list[Field], rules: list[Rule], errors: list[ErrorEntry]
) -> MessageMapping:
    required_names = {f.name for f in fields if _has(f, ConstraintKind.REQUIRED)}
    required: dict[str, str] = {}
    for_rules: list[ErrorEntry] = []
    unmatched: list[ErrorEntry] = []
    for error in errors:
        if not error.condition.endswith(MISSING_SUFFIX):
            for_rules.append(error)
            continue
        name = error.condition.removesuffix(MISSING_SUFFIX)
        if name in required_names and name not in required:
            required[name] = error.message
        else:
            unmatched.append(error)
    conditional_count = sum(1 for rule in rules if rule.is_conditional)
    rule_messages: list[str | None] = [
        error.message for error in for_rules[:conditional_count]
    ]
    rule_messages += [None] * (conditional_count - len(rule_messages))
    unmatched += for_rules[conditional_count:]
    unmatched.sort(key=lambda error: error.line)
    return MessageMapping(required, rule_messages, unmatched)


# 🔵 Intent: FR-023/024 行番号の昇順、line=None は最後。安定ソートなので積んだ順
#    （解析由来 → 導出由来、行の中の出現順）を保つ（dev-impl 006 で確定）。
def sort_issues(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda issue: (issue.line is None, issue.line or 0))


# 🔵 Intent: FR-007 項目を記載順に、その後ルールを記載順に並べる。
#    要確認は解析由来の後に導出由来（矛盾・余った例外行）を積んで並べ替える。
def derive(spec: Spec) -> DerivationResult:
    mapping = match_messages(spec.fields, spec.rules, spec.errors)
    cases: list[CaseRow] = []
    issues = list(spec.issues)
    for field in spec.fields:
        field_rows, field_issues = field_cases(
            field, spec.fields, mapping.required.get(field.name)
        )
        cases += field_rows
        issues += field_issues
    rule_messages = iter(mapping.rule_messages)
    for rule in spec.rules:
        if rule.is_conditional:
            cases += conditional_cases(rule, spec.fields, next(rule_messages))
        else:
            cases.append(confirm_case(rule, spec.fields))
    issues += [_unmatched_issue(error) for error in mapping.unmatched]
    return DerivationResult(cases, [issue.text for issue in sort_issues(issues)])


def _unmatched_issue(error: ErrorEntry) -> Issue:
    return Issue(
        error.line,
        f"対応するケースがない例外・エラー（{error.line}行目）：{error.condition}",
    )
