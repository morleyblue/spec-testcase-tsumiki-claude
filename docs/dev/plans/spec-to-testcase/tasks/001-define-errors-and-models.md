---
id: "001"
title: "例外とデータモデルを定義する"
status: done
priority: 1
dependencies: []
estimated_complexity: low
---

# Task: 例外とデータモデルを定義する

## Goal

以降のすべてのタスクが使う例外クラスとデータモデル（dataclass・Enum・対応表）を定義し、内部の種類7種から観点・優先度が導出ルール表どおりに引けることをテストで固定する。

関連: FR-008, FR-026, CON-005 ／ AC-003（対応表部分）, AC-013（例外の継承関係）

## Interfaces

```python
# src/testcase_generator/errors.py
class TestcaseGeneratorError(Exception):          # 🔵 FR-026 想定内エラーの基底。main() で捕捉
    """想定内のエラーの基底クラス。"""

class SpecReadError(TestcaseGeneratorError):      # 🔵 FR-102
    def __init__(self, path: str) -> None:        # 🟡 メッセージをここで組み立てる
        super().__init__(f"仕様メモを読み込めません: {path}")
```

```python
# src/testcase_generator/models.py（すべて frozen、順序は list で保持）
class ConstraintKind(Enum):                        # 🔵 FR-002
    REQUIRED = "必須"
    EMAIL = "メール形式"
    MIN_LENGTH = "N文字以上"
    MAX_LENGTH = "最大N文字"

@dataclass(frozen=True)
class Constraint:                                  # 🔵 FR-002
    kind: ConstraintKind
    value: int | None = None                       # MIN_LENGTH / MAX_LENGTH の N
    @property
    def label(self) -> str: ...                    # 🟡 "必須" / "メール形式" / "8文字以上" / "最大64文字"（FR-106 の文言用）

@dataclass(frozen=True)
class Field:                                       # 🔵
    name: str
    constraints: list[Constraint]
    line: int                                      # 🟡 仕様メモの行番号（1始まり）

@dataclass(frozen=True)
class Rule:                                        # 🔵
    text: str
    is_conditional: bool
    line: int                                      # 🟡

@dataclass(frozen=True)
class ErrorEntry:                                  # 🔵
    condition: str
    message: str
    line: int                                      # 🔵 余った行の要確認に使う（FR-107/113）

@dataclass(frozen=True)
class Issue:                                       # 🔵 PRD 5.2
    line: int | None                               # 行のない欠落は None
    text: str                                      # 要確認リストに書く完成した文言

@dataclass(frozen=True)
class Spec:                                        # 🔵
    feature_name: str | None
    fields: list[Field]
    rules: list[Rule]
    errors: list[ErrorEntry]
    issues: list[Issue]

class CaseKind(Enum):                              # 🔵 FR-008（7種）
    FIELD_NORMAL = auto(); BOUNDARY = auto(); REQUIRED_MISSING = auto(); INVALID_FORMAT = auto()
    RULE_SATISFIED = auto(); RULE_UNSATISFIED = auto(); RULE_CONFIRM = auto()

class Viewpoint(Enum):                             # 🔵
    NORMAL = "正常系"; ABNORMAL = "異常系"; BOUNDARY = "境界値"

class Priority(Enum):                              # 🔵
    HIGH = "高"; MEDIUM = "中"

CASE_KIND_TABLE: dict[CaseKind, tuple[Viewpoint, Priority]]   # 🔵 FR-008（引くだけ。反復順を出力に使わない）

@dataclass(frozen=True)
class CaseRow:                                     # 🔵 CON-005（TestCase という名前は使わない）
    kind: CaseKind
    precondition: str
    input: str
    expected: str
    @property
    def viewpoint(self) -> Viewpoint: ...          # CASE_KIND_TABLE[kind][0]
    @property
    def priority(self) -> Priority: ...            # CASE_KIND_TABLE[kind][1]

@dataclass(frozen=True)
class DerivationResult:                            # 🔵 PRD 5.2
    cases: list[CaseRow]
    issues: list[str]                              # 並べ替え済みの要確認の文言
```

## Test Strategy

- [x] `CASE_KIND_TABLE` が7種すべてを持ち、FIELD_NORMAL=(正常系, 中)、BOUNDARY=(境界値, 高)、REQUIRED_MISSING=(異常系, 高)、INVALID_FORMAT=(異常系, 中)、RULE_SATISFIED=(正常系, 中)、RULE_UNSATISFIED=(異常系, 中)、RULE_CONFIRM=(正常系, 中) である（parametrize）
- [x] `CaseRow(kind=CaseKind.BOUNDARY, ...)` の `viewpoint.value` が "境界値"、`priority.value` が "高"
- [x] `Constraint(ConstraintKind.MIN_LENGTH, 8).label == "8文字以上"`、`Constraint(ConstraintKind.MAX_LENGTH, 64).label == "最大64文字"`、`Constraint(ConstraintKind.REQUIRED).label == "必須"`
- [x] `SpecReadError("x.md")` が `TestcaseGeneratorError` のインスタンスで、`str(e) == "仕様メモを読み込めません: x.md"`
- [x] dataclass が frozen で、属性への代入が `dataclasses.FrozenInstanceError` になる（代表1つ）
- [x] pytest 実行時に `CaseRow` などがテストクラスとして収集されない（`PytestCollectionWarning` が出ない）

## Implementation Notes

- 参照: [PRD 5.2](../../../../../.dcs/20261210101303_spec_to_testcase_table/prd.md)、[requirements.md](../requirements.md) FR-008
- `TestcaseGeneratorError` は `Test` で始まるが、`__init__` を持つ Exception のサブクラスなので pytest は収集しない
  - （実装時の訂正）収集はしないが、`PytestCollectionWarning` は出る。クラスに `__test__ = False` を付けて除外し、pyproject.toml の `filterwarnings` でこの警告をエラーにして再発に気づけるようにした
- 既存 `cli.py` の `CliError` はこのタスクでは消さない（008 で置き換える）
- 公開関数・プロパティに型ヒントを付ける

## Files

- 新規: src/testcase_generator/errors.py
- 新規: src/testcase_generator/models.py
- テスト: tests/test_models.py
