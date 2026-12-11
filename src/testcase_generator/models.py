"""仕様メモの解析結果とテストケース表の行を表すデータモデル。

すべて frozen にし、順序は list で保持する（出力順は入力の出現順に従うため）。
"""

from dataclasses import dataclass
from enum import Enum, auto


# 🔵 Intent: FR-002 項目に付く制約の4種。値は仕様メモ上の書き方の目安。
class ConstraintKind(Enum):
    REQUIRED = "必須"
    EMAIL = "メール形式"
    MIN_LENGTH = "N文字以上"
    MAX_LENGTH = "最大N文字"


# 🔵 Intent: FR-002 制約1つ。value は MIN_LENGTH / MAX_LENGTH の N のみ持つ。
@dataclass(frozen=True)
class Constraint:
    kind: ConstraintKind
    value: int | None = None

    # 🟡 Intent: FR-106 の文言用。N を埋めた表示名を返す（例: "8文字以上"）。
    @property
    def label(self) -> str:
        if self.kind is ConstraintKind.MIN_LENGTH:
            return f"{self.value}文字以上"
        if self.kind is ConstraintKind.MAX_LENGTH:
            return f"最大{self.value}文字"
        return self.kind.value


# 🔵 Intent: 入力項目1つ。line は仕様メモの行番号（1始まり）で要確認の文言に使う。
@dataclass(frozen=True)
class Field:
    name: str
    constraints: list[Constraint]
    line: int


# 🔵 Intent: ルール1つ。is_conditional は「〜場合」などの条件付きルールかどうか。
@dataclass(frozen=True)
class Rule:
    text: str
    is_conditional: bool
    line: int


# 🔵 Intent: エラー表示の対応1行。line は使われなかった行の要確認（FR-107/113）に使う。
@dataclass(frozen=True)
class ErrorEntry:
    condition: str
    message: str
    line: int


# 🔵 Intent: PRD 5.2 要確認1件。行のない欠落（セクションなしなど）は line=None。
@dataclass(frozen=True)
class Issue:
    line: int | None
    text: str


# 🔵 Intent: 仕様メモの解析結果全体。解析で見つかった要確認も issues に持つ。
@dataclass(frozen=True)
class Spec:
    feature_name: str | None
    fields: list[Field]
    rules: list[Rule]
    errors: list[ErrorEntry]
    issues: list[Issue]


# 🔵 Intent: FR-008 内部の種類7種。観点・優先度は CASE_KIND_TABLE で引く。
class CaseKind(Enum):
    FIELD_NORMAL = auto()
    BOUNDARY = auto()
    REQUIRED_MISSING = auto()
    INVALID_FORMAT = auto()
    RULE_SATISFIED = auto()
    RULE_UNSATISFIED = auto()
    RULE_CONFIRM = auto()


class Viewpoint(Enum):
    NORMAL = "正常系"
    ABNORMAL = "異常系"
    BOUNDARY = "境界値"


class Priority(Enum):
    HIGH = "高"
    MEDIUM = "中"


# 🔵 Intent: FR-008 導出ルール表。引くためだけに使い、反復順を出力順に使わない。
CASE_KIND_TABLE: dict[CaseKind, tuple[Viewpoint, Priority]] = {
    CaseKind.FIELD_NORMAL: (Viewpoint.NORMAL, Priority.MEDIUM),
    CaseKind.BOUNDARY: (Viewpoint.BOUNDARY, Priority.HIGH),
    CaseKind.REQUIRED_MISSING: (Viewpoint.ABNORMAL, Priority.HIGH),
    CaseKind.INVALID_FORMAT: (Viewpoint.ABNORMAL, Priority.MEDIUM),
    CaseKind.RULE_SATISFIED: (Viewpoint.NORMAL, Priority.MEDIUM),
    CaseKind.RULE_UNSATISFIED: (Viewpoint.ABNORMAL, Priority.MEDIUM),
    CaseKind.RULE_CONFIRM: (Viewpoint.NORMAL, Priority.MEDIUM),
}


# 🔵 Intent: CON-005 テストケース表の1行。
#    TestCase という名前は pytest の収集対象と紛れるので使わない。
#    観点・優先度は保持せず kind から導出し、表との食い違いを起こさない。
@dataclass(frozen=True)
class CaseRow:
    kind: CaseKind
    precondition: str
    input: str
    expected: str

    @property
    def viewpoint(self) -> Viewpoint:
        return CASE_KIND_TABLE[self.kind][0]

    @property
    def priority(self) -> Priority:
        return CASE_KIND_TABLE[self.kind][1]


# 🔵 Intent: PRD 5.2 導出の結果。issues は並べ替え済みの要確認の文言。
@dataclass(frozen=True)
class DerivationResult:
    cases: list[CaseRow]
    issues: list[str]
