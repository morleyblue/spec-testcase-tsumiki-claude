---
id: "003"
title: "項目・制約語・ルール・例外行を解析する"
status: done
priority: 2
dependencies: ["002"]
estimated_complexity: medium
---

# Task: 項目・制約語・ルール・例外行を解析する

## Goal

3つの既知の節の行を `Field` / `Rule` / `ErrorEntry` に変換し、解釈できない制約語と書式に合わない行を行番号付きの `Issue` として記録する。spec_sample.md を AC-002 どおりの `Spec` にする。

関連: FR-002, FR-003, FR-004, FR-006, FR-103, FR-104, FR-024 ／ AC-002, AC-012

## Interfaces

```python
# src/testcase_generator/spec_parser.py（002 に追加）
def is_conditional_rule(text: str) -> bool: ...                   # 🔵 FR-003。「たら」を含むか。判定はこの関数だけで行う
def parse_constraint(word: str) -> Constraint | None: ...         # 🔵 FR-002/103。解釈できなければ None
    # "必須" / "メール形式" / r"([0-9]+)文字以上" / r"最大([0-9]+)文字"（N は ASCII 数字のみ 🟡）
def parse_field_line(body: str, line: int) -> tuple[Field | None, list[Issue]]: ...   # 🟡 テスト単位
    # body は "- " を外した本文。"項目名：制約、制約…"（全角コロン「：」・読点「、」）
    # 形が合わなければ (None, [書式に合わない行])。解釈できない語ごとに Issue を出し、読めた制約だけで Field を作る
def parse_error_line(body: str, line: int) -> ErrorEntry | None: ...                   # 🔵 FR-004
    # r"^(.+?)\s*→\s*「(.+)」$"。合わなければ None（呼び出し側で書式に合わない行にする）
```

- 文言（行番号は1始まり）🔵 DP-6:
  - `解釈できない制約語（N行目）：<項目名>の「<語>」`
  - `書式に合わない行（N行目）：<行の内容>`（行の内容は行全体をそのまま）
- 空の制約（`、、` や末尾の `、`）は無視する 🟡
- 処理ルールの節は `- 文` であれば何でもルール（書式違反になるのは `- ` で始まらない行） 🔵
- 1行から複数の Issue が出るときは行の中の出現順（FR-024） 🟡

## Test Strategy

- [x] spec_sample.md で fields が `[Field("メールアドレス", [必須, メール形式, 最大100], line=4), Field("パスワード", [必須, 8以上, 最大64], line=5)]`
- [x] spec_sample.md で rules が2件、1件目 `is_conditional=True`・2件目 `False`、errors が3件（条件・メッセージ・行番号 12〜14）で、※行は errors に入らない
- [x] `parse_constraint("最大100文字s")` は None、`parse_constraint("８文字以上")`（全角数字）も None
- [x] `- メールアドレス：必須、最大100文字s` の行は Field（制約は必須だけ）と `解釈できない制約語（N行目）：メールアドレスの「最大100文字s」` を返す
- [x] 1行に解釈できない語が2つあると、Issue が語の出現順に2件
- [x] 全角コロンのない `- メールアドレス 必須` は Field を作らず `書式に合わない行（N行目）：- メールアドレス 必須`
- [x] 例外・エラー節の `- 未入力のとき エラー`（→ と「」なし）は `書式に合わない行` になり、errors に入らない
- [x] `is_conditional_rule("一致したらログイン成功")` が True、`is_conditional_rule("パスワードは画面に表示しない")` が False

## Implementation Notes

- 参照: [requirements.md](../requirements.md) FR-002〜004, FR-103, FR-104 ／ [acceptance-criteria.md](../acceptance-criteria.md) AC-002, AC-012
- 002 で作った節の分割に、各節の行の変換を足す。002 のテストを壊さない
- `re` は標準ライブラリ。`[0-9]` を明示して全角数字を受け付けない
- 例外は投げない（寛容方式）
- （dev-impl 時のヒアリングで確定）`parse_field_line` は形が合わないとき `(None, [])` を返し、`書式に合わない行` は呼び出し側が元の行全体から作る。body には `- ` がなく、行全体を復元できないため（`parse_error_line` と同じ役割分担）
- （dev-impl 時のヒアリングで確定）項目名が空（`- ：必須`）は書式に合わない行、制約が空（`- 備考欄：`）は制約なしの項目にする
- 3つの節とも `- ` で始まらない行は書式に合わない行にする

## Files

- 変更: src/testcase_generator/spec_parser.py
- テスト: tests/test_spec_parser.py
