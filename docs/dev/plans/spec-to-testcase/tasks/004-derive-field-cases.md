---
id: "004"
title: "項目系ケースを導出する"
status: done
priority: 2
dependencies: ["001"]
estimated_complexity: medium
---

# Task: 項目系ケースを導出する

## Goal

1つの項目から「項目の正常系 → 境界値 → 必須未入力 → 形式不正」の順でケースを作る関数群を実装し、TC-001〜011 の事前条件・入力・期待結果を再現する。必須未入力のメッセージは引数で受け取る（対応付けは 006）。

関連: FR-009〜013, FR-106, FR-115, FR-202〜205 ／ AC-004, AC-005, AC-006

## Interfaces

```python
# src/testcase_generator/derivation.py
NO_ERROR = "入力エラーにならない"                                   # 🔵
NO_MESSAGE = "入力エラーになる（メッセージは仕様に記載なし）"          # 🔵

def field_precondition(fields: list[Field], target: Field) -> str: ...   # 🔵 FR-009/203
    # 対象以外を記載順に「・」でつなぎ「<A>・<B>に正常値を入力済み」。他になければ「なし」
def length_bounds(field: Field) -> tuple[int | None, int | None]: ...     # 🟡 同種が重複したら最初の1つ
def is_contradictory(field: Field) -> bool: ...                          # 🟡 FR-106 下限＞上限
def normal_value(field: Field) -> str: ...                               # 🔵 FR-010
    # メール形式 → "user@example.com"。文字数制約あり → f"{(lo+hi)//2}文字"（下限なし=1、上限なし=下限×2）。なし → "任意の値"
def field_cases(field: Field, fields: list[Field], required_message: str | None) -> tuple[list[CaseRow], list[Issue]]: ...
    # 🔵 FR-011〜013, 202, 204, 205, 115。矛盾時は境界値を作らず Issue を返す
```

- 境界値の入力: メール形式の項目は `<項目名> = メール形式でN文字`、それ以外は `<項目名> = N文字` 🔵
- 範囲外の境界値・形式不正の期待結果は `NO_MESSAGE`、範囲内は `NO_ERROR` 🔵
- 必須未入力: 入力 `<項目名> = 未入力`、期待結果 `「<メッセージ>」が表示される`（メッセージなしなら `NO_MESSAGE`、FR-115 🟡）
- 形式不正: 入力 `<項目名> = @ を含まない値` 🔵
- 矛盾の Issue: `矛盾した制約（N行目）：<項目名>の「<下限の語>」と「<上限の語>」`（N は Field.line、語は `Constraint.label`） 🟡 FR-106

## Test Strategy

- [x] サンプルのメールアドレス（メッセージ「メールアドレスを入力してください」）から TC-001〜005 の5件が正解出力と同じ kind・事前条件・入力・期待結果で、順序どおり
- [x] サンプルのパスワードから TC-006〜011 の6件（正常値は `36文字`）が同様に一致する
- [x] 項目が1つだけのとき事前条件は「なし」、3つのときは「<A>・<C>に正常値を入力済み」（対象を除き記載順）
- [x] 下限だけ（`8文字以上`）の項目は境界値2件（7文字・8文字）、正常値は `12文字`（(8+16)//2）
- [x] 上限だけ（`最大10文字`、メール形式なし）の項目は境界値2件（10文字・11文字）、正常値は `5文字`（(1+10)//2）
- [x] 制約語なしの項目は正常系1件だけ（入力 `<項目名> = 任意の値`）
- [x] `20文字以上、最大10文字` の項目は境界値を作らず、Issue `矛盾した制約（N行目）：<項目名>の「20文字以上」と「最大10文字」` を返し、正常系・必須は作る
- [x] 必須でメッセージが None のとき、必須未入力の期待結果が `入力エラーになる（メッセージは仕様に記載なし）`

## Implementation Notes

- 参照: [acceptance-criteria.md](../acceptance-criteria.md) AC-001 の正解出力（TC-001〜011 の文言をテストの期待値に使う）、AC-004〜006
- `models.py` だけに依存させる（spec_parser を import しない）。テストでは `Field` を直接組み立てる
- 文言は正解出力と一字一句合わせる（全角・半角、スペースに注意。`@ を含まない値` の @ の後は半角スペース）
- （dev-impl 時のヒアリングで確定）FR-106・FR-115・FR-205 は書かれたとおり採用（requirements.md を 🔵 に更新）
- （dev-impl 時のヒアリングで確定）同じ種類の文字数制約が重複したら最初の1つを使い、要確認は出さない
- （dev-impl 時のヒアリングで確定）下限0でも境界値「-1文字」をそのまま作る
- メール形式の項目は、文字数制約があっても正常値を `user@example.com` にする（FR-010 の記載順どおり）

## Files

- 新規: src/testcase_generator/derivation.py
- テスト: tests/test_derivation.py
