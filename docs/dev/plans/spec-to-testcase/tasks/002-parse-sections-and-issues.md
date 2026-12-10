---
id: "002"
title: "節の分割と※行・欠落・未知の節を扱う"
status: pending
priority: 2
dependencies: ["001"]
estimated_complexity: medium
---

# Task: 節の分割と※行・欠落・未知の節を扱う

## Goal

仕様メモを1回の走査で節に分け、機能名・※行・見出しや節の欠落・未知の節・どの節にも属さない行を、決まった文言と順序の `Issue` として記録する。節の中身（項目・ルール・例外行）の解析は 003 で行い、本タスクでは各節の行を行番号付きで集めるところまでを作る。

関連: FR-001, FR-005, FR-006, FR-105, FR-114, FR-024 ／ AC-002, AC-011（parser 側）, AC-012

## Interfaces

```python
# src/testcase_generator/spec_parser.py
HEADING_FEATURE = "# 仕様メモ："                  # 🔵
SECTION_FIELDS = "## 入力項目と制約"              # 🔵
SECTION_RULES = "## 処理ルール"                   # 🔵
SECTION_ERRORS = "## 例外・エラー"                # 🔵

def parse_spec(text: str) -> Spec: ...            # 🔵 FR-001〜006。003 で節の中身の解析を足す
```

- 行番号は1始まり。`text.splitlines()` で分ける 🔵
- ※行: 行頭の `- ` を外した本文、または行そのものが `※` で始まれば、どの節にあっても `Issue(line, 本文から※を除いたもの)` 🟡（FR-005）。※行は書式違反にしない
- 欠落: 走査の最後に、見つからなかったものを `# 仕様メモ：` → `## 入力項目と制約` → `## 処理ルール` → `## 例外・エラー` の順で `Issue(None, "見出し・節がない：<見出し名>")` 🔵（FR-105, FR-023）
- 未知の `##` 節: 見出しごとに `Issue(line, "解釈しない節（N行目）：<見出し>")` を1件、節の中の行は無視 🔵（FR-114）
- どの節にも属さない本文行（空行を除く）: `Issue(line, "書式に合わない行（N行目）：<行の内容>")` 🔵（FR-114）
- 2つ目の `# 仕様メモ：` や他の `#` 見出しは「書式に合わない行」、既知の節が重複したら同じ節として続けて読む 🟡

## Test Strategy

- [ ] spec_sample.md の全文から `feature_name == "ログイン機能"`、issues が `[Issue(15, "失敗が何回続いたらロックするかは未定（要確認にしたい例）")]` だけになる（例外・エラー節内の `- ※…` 行が書式違反にならない）
- [ ] `## 処理ルール` 内にある `- ※…` 行も未定事項として issues に入る（どの節でも同じ扱い）
- [ ] `# 仕様メモ：` 見出しがない入力では `feature_name is None` で、issues の末尾に `見出し・節がない：# 仕様メモ：` が入る
- [ ] 4つすべてが欠けた入力（空文字列）では、issues が欠落4件だけで、順序が `# 仕様メモ：` → `## 入力項目と制約` → `## 処理ルール` → `## 例外・エラー`
- [ ] `## 備考` 節（中に2行）があると `解釈しない節（N行目）：## 備考` が1件だけ入り、中の行は issues に入らない
- [ ] 見出しより前の本文行 `メモです` が `書式に合わない行（1行目）：メモです` として入る。空行は入らない
- [ ] 行番号付きの issues は出現順（行番号の昇順）に積まれ、line=None の欠落はそれより後ろに並ぶ

## Implementation Notes

- 参照: [requirements.md](../requirements.md) FR-005, FR-105, FR-114 ／ [acceptance-criteria.md](../acceptance-criteria.md) AC-002, AC-012
- 本タスク時点では、既知の節の行は解析せず内部で保持するだけでよい（003 で `Field`/`Rule`/`ErrorEntry` に変換）。`Spec.fields` などは空リストでテストしてよい
- 正規表現を使う場合も、行の順序を保つ（set・dict の反復順を出力順に使わない）
- 例外は投げない（寛容方式、FR-401）

## Files

- 新規: src/testcase_generator/spec_parser.py
- テスト: tests/test_spec_parser.py
