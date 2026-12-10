---
id: "006"
title: "メッセージを対応付け、derive と要確認の並べ替えを組み立てる"
status: pending
priority: 2
dependencies: ["003", "005"]
estimated_complexity: medium
---

# Task: メッセージを対応付け、derive と要確認の並べ替えを組み立てる

## Goal

例外・エラー行を必須未入力と条件付きルールの不成立に対応付け、項目系・ルール系のケースを正しい順に並べた `DerivationResult` を返す `derive()` を実装する。parser と derivation の両方から出る要確認を1か所で並べ替える。

関連: FR-007, FR-019, FR-020, FR-023, FR-024, FR-107, FR-113 ／ AC-003, AC-009, AC-011

## Interfaces

```python
# src/testcase_generator/derivation.py（005 に追加）
@dataclass(frozen=True)
class MessageMapping:                                              # 🔵 FR-019
    required: dict[str, str]          # 項目名 → メッセージ（引くだけ。反復順を出力に使わない）
    rule_messages: list[str | None]   # 条件付きルールの記載順に対応
    unmatched: list[ErrorEntry]       # 余った例外行（FR-107/113）

def match_messages(fields: list[Field], rules: list[Rule], errors: list[ErrorEntry]) -> MessageMapping: ...  # 🔵
def sort_issues(issues: list[Issue]) -> list[Issue]: ...          # 🔵 FR-023/024 key=(line is None, line or 0) の安定ソート
def derive(spec: Spec) -> DerivationResult: ...                    # 🔵 FR-007
```

- 対応付け（DP-4・FR-113）🔵:
  1. 条件が `<項目名>未入力` で、その項目が存在し「必須」を持つ行 → その項目の必須未入力。同じ項目の2行目以降は余り 🟡
  2. 条件が `<項目名>未入力` だが項目がない、または必須がない行 → 余り（ルールに回さない）
  3. 残りの行 → 条件付きルールに記載順で1行ずつ。足りないルールは None
- 余りの Issue: `対応するケースがない例外・エラー（N行目）：<条件>` 🔵
- derive の組み立て: 項目を記載順に `field_cases`、続けてルールを記載順に（条件付き→`conditional_cases`、決まりごと→`confirm_case`）
- 要確認: `spec.issues`（parser 由来）＋ derivation 由来（矛盾・余り）を `sort_issues` に通し `.text` の list にする 🟡（同じ行は parser 由来が先、line=None は parser が決めた順で末尾）

## Test Strategy

- [ ] spec_sample.md を parse → derive すると、cases が14件で kind の並びが正解出力の観点と一致し、issues が `["失敗が何回続いたらロックするかは未定（要確認にしたい例）"]`
- [ ] サンプルの `match_messages`: required がメールアドレス・パスワードの2件、rule_messages が `["メールアドレスまたはパスワードが正しくありません"]`、unmatched が空
- [ ] 例外行が条件付きルールより多いと、余った行が `対応するケースがない例外・エラー（N行目）：<条件>` で要確認に入る
- [ ] 条件付きルールが例外行より多いと、余ったルールの不成立の期待結果が `入力エラーになる（メッセージは仕様に記載なし）`
- [ ] 必須のない項目の `<項目名>未入力` 行はルールに対応付けられず、要確認に入る（FR-113）
- [ ] `sort_issues` が `[Issue(None,"a"), Issue(9,"b"), Issue(3,"c"), Issue(9,"d")]` を `[c, b, d, a]` の順にする（安定ソート）
- [ ] ※行（14行目）と矛盾（5行目）と余った例外行（12行目）と節の欠落が混在するとき、`5 → 12 → 14 → 欠落` の順になる

## Implementation Notes

- 参照: [acceptance-criteria.md](../acceptance-criteria.md) AC-003, AC-009, AC-011
- `derive` のテストでは spec_parser.parse_spec で作った Spec を使ってよい（テストからの import は可。実装の derivation は spec_parser を import しない）
- dict は対応付けの参照だけに使い、出力の順序は fields・rules の list 順で決める（FR-402）

## Files

- 変更: src/testcase_generator/derivation.py
- テスト: tests/test_derivation.py
