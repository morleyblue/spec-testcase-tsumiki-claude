---
id: "007"
title: "Markdown 表と要確認リストを出力する"
status: pending
priority: 3
dependencies: ["001"]
estimated_complexity: low
---

# Task: Markdown 表と要確認リストを出力する

## Goal

`DerivationResult` を PRD 5.4 の体裁の Markdown 文字列に変換する。ID 採番・ヘッダ・空行・末尾改行・0件時の扱いをテストで固定する。

関連: FR-021, FR-022, FR-111, FR-112 ／ AC-010

## Interfaces

```python
# src/testcase_generator/renderer.py
HEADER = "| ID | 観点 | 事前条件 | 入力 | 期待結果 | 優先度 |"          # 🔵 FR-021
SEPARATOR = "|----|------|----------|------|----------|--------|"       # 🔵 正解出力と同じ

def format_case_id(index: int) -> str: ...            # 🔵 1 → "TC-001"、10 → "TC-010"
def render_table(cases: list[CaseRow]) -> list[str]: ...   # 🟡 テスト単位。[HEADER, SEPARATOR, 行…]
def render(result: DerivationResult) -> str: ...      # 🔵 FR-022/111/112
```

- 行の形: `| TC-001 | <観点> | <事前条件> | <入力> | <期待結果> | <優先度> |`（観点・優先度は `CaseRow.viewpoint.value` / `priority.value`） 🔵
- 体裁 🔵 PRD 5.4:
  1. 1行目から表（見出し・機能名なし）
  2. 要確認が1件以上: 表の後に空行1つ、`**要確認事項**`、`- <文言>` を順に
  3. 要確認が0件: 表で終わる（空行・見出しを出さない）
  4. 全体は改行1つで終わる（`"\n".join(lines) + "\n"`）
- セル内の `|` はエスケープしない（MVP の範囲外） 🟡

## Test Strategy

- [ ] `format_case_id(1) == "TC-001"`、`format_case_id(10) == "TC-010"`、`format_case_id(123) == "TC-123"`
- [ ] ケース2件・要確認1件の結果が、`HEADER\nSEPARATOR\n行1\n行2\n\n**要確認事項**\n- 文言\n` と完全一致する
- [ ] 要確認0件では `**要確認事項**` を含まず、末尾が表の最終行＋`\n` で終わる
- [ ] ケース0件・要確認0件では `HEADER\nSEPARATOR\n` だけ（FR-111）
- [ ] ケース0件・要確認2件では `HEADER\nSEPARATOR\n\n**要確認事項**\n- a\n- b\n`
- [ ] 出力が `\n\n` で終わらない（末尾の余分な空行がない）

## Implementation Notes

- 参照: [PRD 5.4](../../../../../.dcs/20261210101303_spec_to_testcase_table/prd.md)、[acceptance-criteria.md](../acceptance-criteria.md) AC-010
- models.py だけに依存。テストでは `CaseRow` と `DerivationResult` を直接組み立てる
- 改行は LF 固定（`os.linesep` を使わない）

## Files

- 新規: src/testcase_generator/renderer.py
- テスト: tests/test_renderer.py
