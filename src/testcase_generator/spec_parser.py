"""仕様メモ（Markdown）を解析して Spec を作る。

書式違反があっても例外は投げず、要確認（Issue）として記録して続ける（寛容方式、FR-401）。
"""

import re
from dataclasses import dataclass, field

from testcase_generator.models import (
    Constraint,
    ConstraintKind,
    ErrorEntry,
    Field,
    Issue,
    Rule,
    Spec,
)

HEADING_FEATURE = "# 仕様メモ："
SECTION_FIELDS = "## 入力項目と制約"
SECTION_RULES = "## 処理ルール"
SECTION_ERRORS = "## 例外・エラー"

# 🔵 Intent: FR-023 欠落を報告する順序。dict や set の反復順に頼らず、タプルで固定する。
_REQUIRED_HEADINGS = (HEADING_FEATURE, SECTION_FIELDS, SECTION_RULES, SECTION_ERRORS)
_KNOWN_SECTIONS = (SECTION_FIELDS, SECTION_RULES, SECTION_ERRORS)

# 🟡 Intent: 未知の ## 節の中にいることを表す印。既知の節名と重ならない値にする。
_UNKNOWN_SECTION = "unknown"

# 🟡 Intent: N は ASCII 数字だけを受け付ける（全角数字は解釈できない語にする）。
_MIN_LENGTH_PATTERN = re.compile(r"([0-9]+)文字以上")
_MAX_LENGTH_PATTERN = re.compile(r"最大([0-9]+)文字")
# 🔵 Intent: FR-004「条件 → 「メッセージ」」の形。
_ERROR_LINE_PATTERN = re.compile(r"(.+?)\s*→\s*「(.+)」")


# 🟡 Intent: 1回の走査の結果。既知の節の行は節ごとに変換するため、行番号付きで残す。
@dataclass
class _ScanResult:
    feature_name: str | None = None
    found_headings: set[str] = field(default_factory=set)
    section_lines: dict[str, list[tuple[int, str]]] = field(
        default_factory=lambda: {name: [] for name in _KNOWN_SECTIONS}
    )
    issues: list[Issue] = field(default_factory=list)


# 🔵 Intent: FR-001〜006 仕様メモ全体を Spec にする。
#    issues は行番号の昇順、そのあとに line=None の欠落を並べる（FR-023）。
def parse_spec(text: str) -> Spec:
    scan = _scan(text)
    issues = list(scan.issues)
    fields = _parse_fields(scan.section_lines[SECTION_FIELDS], issues)
    rules = _parse_rules(scan.section_lines[SECTION_RULES], issues)
    errors = _parse_errors(scan.section_lines[SECTION_ERRORS], issues)
    issues += [
        Issue(None, f"見出し・節がない：{heading}")
        for heading in _REQUIRED_HEADINGS
        if heading not in scan.found_headings
    ]
    return Spec(
        feature_name=scan.feature_name,
        fields=fields,
        rules=rules,
        errors=errors,
        issues=_sort_issues(issues),
    )


# 🔵 Intent: FR-003「たら」を含むルールを条件付きとする。判定はこの関数だけで行う。
def is_conditional_rule(text: str) -> bool:
    return "たら" in text


# 🔵 Intent: FR-002/103 制約語1つを Constraint にする。解釈できなければ None。
#    fullmatch で語全体を見て、「最大100文字s」のような余分のある語を受け付けない。
def parse_constraint(word: str) -> Constraint | None:
    if word == ConstraintKind.REQUIRED.value:
        return Constraint(ConstraintKind.REQUIRED)
    if word == ConstraintKind.EMAIL.value:
        return Constraint(ConstraintKind.EMAIL)
    if match := _MIN_LENGTH_PATTERN.fullmatch(word):
        return Constraint(ConstraintKind.MIN_LENGTH, int(match.group(1)))
    if match := _MAX_LENGTH_PATTERN.fullmatch(word):
        return Constraint(ConstraintKind.MAX_LENGTH, int(match.group(1)))
    return None


# 🔵 Intent: FR-002/103「項目名：制約、制約…」を Field にし、
#    解釈できない語ごとに Issue を出す。以下はヒアリングで確定:
#    - 形が合わなければ (None, []) を返し、書式違反は呼び出し側で作る。
#    - 項目名が空なら形が合わないとみなし、制約が空なら制約なしの項目にする。
def parse_field_line(body: str, line: int) -> tuple[Field | None, list[Issue]]:
    name, colon, rest = body.partition("：")
    name = name.strip()
    if not colon or not name:
        return None, []
    constraints: list[Constraint] = []
    issues: list[Issue] = []
    for word in (w.strip() for w in rest.split("、")):
        if not word:
            continue
        constraint = parse_constraint(word)
        if constraint is None:
            issues.append(
                Issue(line, f"解釈できない制約語（{line}行目）：{name}の「{word}」")
            )
        else:
            constraints.append(constraint)
    return Field(name, constraints, line), issues


# 🔵 Intent: FR-004「条件 → 「メッセージ」」を ErrorEntry にする。合わなければ None。
def parse_error_line(body: str, line: int) -> ErrorEntry | None:
    match = _ERROR_LINE_PATTERN.fullmatch(body)
    if match is None:
        return None
    return ErrorEntry(match.group(1).strip(), match.group(2), line)


def _parse_fields(lines: list[tuple[int, str]], issues: list[Issue]) -> list[Field]:
    fields: list[Field] = []
    for line_no, line in lines:
        body = _list_body(line)
        if body is not None:
            parsed, line_issues = parse_field_line(body, line_no)
            if parsed is not None:
                issues.extend(line_issues)
                fields.append(parsed)
                continue
        issues.append(_format_error(line_no, line))
    return fields


def _parse_rules(lines: list[tuple[int, str]], issues: list[Issue]) -> list[Rule]:
    rules: list[Rule] = []
    for line_no, line in lines:
        body = _list_body(line)
        if body is None:
            issues.append(_format_error(line_no, line))
            continue
        rules.append(Rule(body, is_conditional_rule(body), line_no))
    return rules


def _parse_errors(
    lines: list[tuple[int, str]], issues: list[Issue]
) -> list[ErrorEntry]:
    errors: list[ErrorEntry] = []
    for line_no, line in lines:
        body = _list_body(line)
        parsed = None if body is None else parse_error_line(body, line_no)
        if parsed is None:
            issues.append(_format_error(line_no, line))
            continue
        errors.append(parsed)
    return errors


# 🔵 Intent: 3つの節はどれも「- 」で始まる箇条書き。そうでなければ None（書式違反）。
def _list_body(line: str) -> str | None:
    stripped = line.strip()
    if not stripped.startswith("- "):
        return None
    return stripped.removeprefix("- ").strip()


# 🟡 Intent: 行ごとに「いまどの節にいるか」を持って振り分ける。判定の優先順は
#    空行 → ## 見出し → # 見出し → 未知の節の中 → ※行
#    → 既知の節の行 → どの節でもない行。
def _scan(text: str) -> _ScanResult:
    scan = _ScanResult()
    section: str | None = None
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("## "):
            section = _enter_section(scan, stripped, line_no)
            continue
        if stripped.startswith("# "):
            # 🔵 ヒアリングで確定: # は ## より上位の見出しなので、ここで節を区切る。
            section = None
            _read_hash_heading(scan, line, stripped, line_no)
            continue
        if section == _UNKNOWN_SECTION:
            # 🔵 ヒアリングで確定: 未知の節の中は※行も含めて無視する（FR-114 を優先）。
            continue
        note = _note_text(stripped)
        if note is not None:
            scan.issues.append(Issue(line_no, note))
        elif section is not None:
            scan.section_lines[section].append((line_no, line))
        else:
            scan.issues.append(_format_error(line_no, line))
    return scan


# 🔵 Intent: FR-114 既知の節なら名前を返し、重複しても同じ節として続けて読む（🟡）。
#    未知の節は見出しごとに1件だけ要確認にする。
def _enter_section(scan: _ScanResult, heading: str, line_no: int) -> str:
    if heading in _KNOWN_SECTIONS:
        scan.found_headings.add(heading)
        return heading
    scan.issues.append(Issue(line_no, f"解釈しない節（{line_no}行目）：{heading}"))
    return _UNKNOWN_SECTION


# 🟡 Intent: 最初の「# 仕様メモ：」だけを機能名として読む。
#    2つ目や他の # 見出しは書式違反にする。
def _read_hash_heading(
    scan: _ScanResult, line: str, stripped: str, line_no: int
) -> None:
    is_first_feature = HEADING_FEATURE not in scan.found_headings
    if stripped.startswith(HEADING_FEATURE) and is_first_feature:
        scan.found_headings.add(HEADING_FEATURE)
        scan.feature_name = stripped.removeprefix(HEADING_FEATURE).strip()
        return
    scan.issues.append(_format_error(line_no, line))


# 🟡 Intent: FR-005 行頭の「- 」を外した本文が ※ で始まれば、※ を除いた本文を返す。
def _note_text(stripped: str) -> str | None:
    body = stripped.removeprefix("- ")
    if body.startswith("※"):
        return body.removeprefix("※").strip()
    return None


# 🔵 Intent: FR-114 書式に合わない行の文言。行の内容は行全体をそのまま載せる。
def _format_error(line_no: int, line: str) -> Issue:
    return Issue(line_no, f"書式に合わない行（{line_no}行目）：{line}")


# 🔵 Intent: FR-023/024 行番号の昇順、line=None は最後。安定ソートなので
#    同じ行から出た複数の要確認は積んだ順（行の中の出現順）を保つ。
def _sort_issues(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda issue: (issue.line is None, issue.line or 0))
