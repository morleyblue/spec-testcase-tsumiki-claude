# 進捗メモ（再開用）

最終更新: 2026-12-11

## 現在地

tsumiki の流れのうち、**dev-verify まで完了**（VERIFY_PASSED。テスト99件・カバレッジ99%・ゴールデン一致、version 0.2.0）。

```
dev-init ✅ → feature-rubber-duck ✅ → dev-plan ✅ → dev-impl ✅ → dev-verify ✅
```

## 次にやること

1. ~~`/tsumiki:dev-impl spec-to-testcase 001`（例外とデータモデル）~~ ✅ 2026-12-11 完了
2. ~~`/tsumiki:dev-impl spec-to-testcase 002`（節の分割と※行・欠落・未知の節）~~ ✅ 2026-12-11 完了
3. ~~`/tsumiki:dev-impl spec-to-testcase 003`（項目・制約語・ルール・例外行の解析）~~ ✅ 2026-12-11 完了
4. ~~`/tsumiki:dev-impl spec-to-testcase 004`（項目系ケースの導出）~~ ✅ 2026-12-11 完了
5. ~~`/tsumiki:dev-impl spec-to-testcase 005`（ルール系ケースの導出）~~ ✅ 2026-12-11 完了
   - 条件部に同じ項目名が2回出ても1回だけ数える（fields_in_text、ヒアリングで確定）
6. ~~`/tsumiki:dev-impl spec-to-testcase 006`（メッセージ対応付けと derive）~~ ✅ 2026-12-11 完了
   - 同じ項目の「未入力」行が2行あれば1行目を採用し、2行目以降は余り（要確認）にする（ヒアリングで確定）
   - 同じ行の要確認は解析由来 → 導出由来の順に並べる（ヒアリングで確定）
7. ~~`/tsumiki:dev-impl spec-to-testcase 007`（Markdown 出力）~~ ✅ 2026-12-11 完了
   - セル内の `|` はエスケープしない（MVP の範囲外。ヒアリングで確定）
8. ~~`/tsumiki:dev-impl spec-to-testcase 008`（CLI 統合・ゴールデンテスト）~~ ✅ 2026-12-11 完了
   - 出力の文字コード・改行は環境に任せる（Linux 前提。ヒアリングで確定）
   - 期待ファイル tests/fixtures/spec_sample_expected.md は AC-001 から機械的に写した。以後変更しない（CON-008）
9. ~~`/tsumiki:dev-impl spec-to-testcase 009`（version と文書の更新）~~ ✅ 2026-12-11 完了
   - version 0.2.0、pyproject・--help の説明文、README を更新（説明文の案はヒアリングで確定）（依存関係は [plan.md](plans/spec-to-testcase/plan.md) の Task Dependency Graph）
   - 004（項目系ケース）と 007（Markdown 出力）は 001 の後なら 002・003 と並行して進めてもよい
10. ~~`/tsumiki:dev-verify spec-to-testcase`~~ ✅ 2026-12-11 完了 → [reports/verify-2026-12-11.md](plans/spec-to-testcase/reports/verify-2026-12-11.md)
   - 残りの提案: requirements.md の FR-017・FR-024 を 🔵 に更新する（任意）

## 主な成果物

| 段階 | ファイル | 内容 |
|---|---|---|
| dev-init | [context.md](context.md) | 技術スタックと規約（Python 3.12+ / argparse / uv / Ruff E,F,I / pytest-cov） |
| rubber-duck | [.dcs/20261210101303_spec_to_testcase_table/](../../.dcs/20261210101303_spec_to_testcase_table/) | 会話の記録、決定事項（context.md）、PRD v1.4（Approved） |
| dev-plan | [plans/spec-to-testcase/](plans/spec-to-testcase/) | 要件（requirements / user-stories / acceptance-criteria）、plan.md、tasks/001〜009 |
| サンプル入力 | [examples/spec_sample.md](../../examples/spec_sample.md) | ログイン機能の仕様メモ |

## 決定事項の正本（どこを見ればよいか）

- **正解出力（テストケース14件＋要確認1件）**: [acceptance-criteria.md の AC-001](plans/spec-to-testcase/acceptance-criteria.md)。要件段階で確定済みで、実装後に比べ直さない。ゴールデンテストが落ちたら実装を直す
- **導出ルール・入力書式・寛容方式・出力の体裁**: [PRD](../../.dcs/20261210101303_spec_to_testcase_table/prd.md) の 3章・5.3・5.4
- **細部（事前条件、正常値、ルール文の変換、メッセージ対応など）**: [requirements.md](plans/spec-to-testcase/requirements.md) の DP-1〜DP-8 と FR

## 進め方の約束

- 学習目的なので、判断が必要な点は解説と推奨案を添えて確認しながら進める。確信度 🟡 の項目もなるべく確認する
- 作業の区切りごとに main にコミットする（push はしない）。コミット前に `uv run ruff check .` / `uv run ruff format --check .` / `uv run pytest` を通す
- Ruff は `.dcs` と `docs` を対象外にしている（Markdown 内の設計用コード例が `ruff format` に引っかかるため）

## 他ツールとの比較メモ

- cc-sdd 版: 15件（TC-013 を「未登録メール」「パスワード不一致」の2件に分けている。要確認は別リスト）
- Muse 版: 12件（項目ごとの正常系 TC-001・TC-006 がない、と推定）
- tsumiki 版: 14件＋要確認1件
