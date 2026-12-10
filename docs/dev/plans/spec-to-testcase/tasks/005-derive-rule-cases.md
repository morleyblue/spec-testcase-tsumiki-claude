---
id: "005"
title: "ルール系ケースを導出する"
status: pending
priority: 2
dependencies: ["004"]
estimated_complexity: medium
---

# Task: ルール系ケースを導出する

## Goal

条件付きルールから成立・不成立の2件、決まりごとから確認の1件を作る関数群を実装し、TC-012〜014 を再現する。キーワード（「登録済み」「一致」）による特別な言い方と汎用の形、FR-116・FR-117 の場合分けを扱う。不成立のメッセージは引数で受け取る（対応付けは 006）。

関連: FR-014〜018, FR-108, FR-116, FR-117 ／ AC-007, AC-008

## Interfaces

```python
# src/testcase_generator/derivation.py（004 に追加）
def split_conditional(text: str) -> tuple[str, str]: ...          # 🔵 FR-014 最初の「たら」で (条件部, 結果部)
def fields_in_text(text: str, fields: list[Field]) -> list[str]: ...   # 🟡 FR-017 出現位置順。同じ位置なら長い名前優先、重なりは取らない
def conditional_cases(rule: Rule, fields: list[Field], message: str | None) -> list[CaseRow]: ...
    # 🔵 FR-014〜016, 108, 116, 117。[成立, 不成立] の2件
def rephrase_negation(text: str) -> str: ...                      # 🔵 FR-018 r"^(.+?)は(.+)しない$" → r"\1が\2されない"。合わなければ原文
def confirm_case(rule: Rule, fields: list[Field]) -> CaseRow: ... # 🔵 FR-018
```

条件付きルールの入力・事前条件（条件部を C、条件部に出る項目を n 件とする）:

| 条件部 | 事前条件 | 成立の入力 | 不成立の入力 |
|---|---|---|---|
| 「一致」あり・n≥2 | 「登録済み」あり→`ユーザーが登録済み`／なし→`なし` | `<1件目> = 登録済みの値、<2件目以降> = 一致する値` | `<A>・<B>… = 一致しない組み合わせ` |
| 「一致」あり・n=1（FR-117） | 同上 | `<A> = 登録済みの値` | `<A> = 一致しない組み合わせ` |
| 上記以外（n=0 の「一致」を含む、FR-016/116/117） | 同上 | `<A>・<B> = 条件「<C>た」を満たす値`（n=0 なら `条件「<C>た」を満たす値`） | `… = 条件「<C>た」を満たさない値` |

- 成立の期待結果は結果部。不成立の期待結果は `「<メッセージ>」が表示される`、メッセージなしは `NO_MESSAGE`（FR-108） 🔵
- 確認ケース: 事前条件 `なし`、入力 `<文中に最初に出る項目名> = 任意の値を入力`（項目名なしは `なし`）、期待結果 `rephrase_negation(text)` 🔵

## Test Strategy

- [ ] サンプルのルール1（メッセージ「メールアドレスまたはパスワードが正しくありません」）から TC-012・TC-013 が正解出力と一字一句一致する
- [ ] サンプルのルール2から TC-014（事前条件 `なし`、入力 `パスワード = 任意の値を入力`、期待結果 `パスワードが画面に表示されない`）が作られる
- [ ] `パスワードを5回間違えたらアカウントをロック` から、事前条件 `なし`、成立 `パスワード = 条件「パスワードを5回間違えた」を満たす値`／`アカウントをロック`、不成立 `…を満たさない値`
- [ ] 項目名が出ない `時刻が0時になったらセッションを切る` は `条件「時刻が0時になった」を満たす値`（項目名部分なし）
- [ ] `登録済みのメールアドレスを入力したらリセットメールを送信`（FR-116）は事前条件 `ユーザーが登録済み`、入力は汎用の形
- [ ] `登録済みのメールアドレスと一致したら…`（FR-117、n=1）は成立 `メールアドレス = 登録済みの値`、不成立 `メールアドレス = 一致しない組み合わせ`
- [ ] メッセージ None の不成立は期待結果 `入力エラーになる（メッセージは仕様に記載なし）`
- [ ] `rephrase_negation("ログを出力する")` は原文のまま

## Implementation Notes

- 参照: [acceptance-criteria.md](../acceptance-criteria.md) AC-007, AC-008、AC-001 の TC-012〜014
- 「たら」の判定は spec_parser の `is_conditional_rule` に任せ、ここでは `Rule.is_conditional` を使う（derivation は spec_parser を import しない）
- `「<C>た」` は条件部の末尾に「た」を足す（例: `一致し` + `た`）

## Files

- 変更: src/testcase_generator/derivation.py
- テスト: tests/test_derivation.py
