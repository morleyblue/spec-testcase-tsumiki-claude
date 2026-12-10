# Plan: spec-to-testcase

> Mode: Full-spec ／ 作成: 2026-12-10 ／ 入力: [PRD v1.3](../../../../.dcs/20261210101303_spec_to_testcase_table/prd.md)

## Requirements Summary

仕様メモ（箇条書き形式の Markdown、1ファイル＝1機能）を渡すと、観点（正常系・異常系・境界値）を網羅したテストケース表の下書き（Markdown）を stdout に出す CLI `testcase-generator` を作る。ルールベースで決定的（同じ入力 → バイト単位で同じ出力）。書式違反は止めずに要確認リストへ回す寛容方式で、エラー終了はファイルを読めない場合だけ（終了コード1）。

MVP の合格基準は、[examples/spec_sample.md](../../../../examples/spec_sample.md) を入力したときの出力が正解出力（テストケース14件＋要確認1件、[AC-001](acceptance-criteria.md)）と完全一致すること（ゴールデンテスト）。

詳細: [requirements.md](requirements.md) | [user-stories.md](user-stories.md) | [acceptance-criteria.md](acceptance-criteria.md)

- 要件: FR 58件 / NFR 9件 / CON 10件（🔵 72 / 🟡 5 / 🔴 0）
- dev-plan ヒアリングでの確定事項: DP-1〜DP-8（requirements.md 冒頭の表）

## Design Overview

### モジュール構成と依存（循環なし）

```
errors.py   （依存なし）  TestcaseGeneratorError / SpecReadError
models.py   （依存なし）  dataclass・Enum・CASE_KIND_TABLE
spec_parser.py  → models   テキスト → Spec（＋ parser 由来の Issue）
derivation.py   → models   Spec → DerivationResult（＋ 矛盾・余った例外行の Issue、要確認の並べ替え）
renderer.py     → models   DerivationResult → Markdown 文字列
cli.py → errors, spec_parser, derivation, renderer, __version__
```

### データフロー

```
argv ─ build_parser().parse_args ─(引数エラー: SystemExit(2))
  └→ read_spec(path) ─(OSError/UnicodeDecodeError → SpecReadError → stderr "error: 仕様メモを読み込めません: <path>"、戻り値1)
       └→ parse_spec(text) → Spec(issues=[※行, 書式違反, 解釈しない節, …, 見出し・節の欠落(line=None)])
            └→ derive(spec) → DerivationResult(cases, issues=list[str])   ※ 並べ替えはここ1か所
                 └→ render(result) → str → sys.stdout.write → 戻り値0
```

### 主なインターフェース（詳細は各タスクの Interfaces）

| モジュール | 公開 API |
|---|---|
| errors | `TestcaseGeneratorError`, `SpecReadError(path: str)` |
| models | `ConstraintKind`, `Constraint`, `Field`, `Rule`, `ErrorEntry`, `Issue`, `Spec`, `CaseKind`, `Viewpoint`, `Priority`, `CASE_KIND_TABLE`, `CaseRow`, `DerivationResult` |
| spec_parser | `parse_spec(text) -> Spec`, `is_conditional_rule`, `parse_constraint`, `parse_field_line`, `parse_error_line` |
| derivation | `derive(spec) -> DerivationResult`, `field_precondition`, `normal_value`, `length_bounds`, `is_contradictory`, `field_cases`, `match_messages`, `fields_in_text`, `split_conditional`, `conditional_cases`, `rephrase_negation`, `confirm_case`, `sort_issues` |
| renderer | `format_case_id`, `render_table`, `render(result) -> str` |
| cli | `build_parser()`, `read_spec(path) -> str`, `main(argv) -> int` |

### 設計上の決定

- 内部の種類 `CaseKind`（7種）→ 観点・優先度は `CASE_KIND_TABLE` の1か所で引く 🔵
- `Field` / `Rule` / `ErrorEntry` / `Issue` は行番号 `line` を持つ（要確認の並べ替えに使う） 🟡
- 要確認の並べ替えは `derivation.sort_issues` が担う（key=`(line is None, line or 0)` の安定ソート。同じ行は parser 由来が先、line=None は parser が決めた順で末尾） 🟡
- 書式違反は例外にしない。例外はファイルを読めない場合の `SpecReadError` だけ 🔵
- 制約語の N は ASCII 数字に限る（全角数字は解釈できない語） 🟡
- BOM 付き UTF-8 は扱わない（1行目の見出しが欠落扱いになる） 🟡

## Task Breakdown（task-breakdown 適用結果）

### 1. ゴール定義

- **ゴール**: `uv run testcase-generator examples/spec_sample.md` の stdout が AC-001 の正解出力とバイト単位で一致し、AC-001〜015・AC-101〜103 を満たすテストが CI（ruff check / ruff format --check / pytest）ですべて通る 🔵
- **制約**: Python 3.12+、標準ライブラリのみ、src レイアウト、cli.py に argparse を集約、`main(argv) -> int`、結果 stdout・エラー stderr、TDD、Ruff E/F/I、1タスク＝dev-impl 1回（テスト1ファイル＋実装1〜2ファイル、テスト3〜8個目安）🔵
- **前提**: プロジェクトのひな形・CI・pytest-cov は導入済み。正解出力は確定済みで変更しない（CON-008） 🔵
- **未確定事項**: なし（🔴 は dev-plan ヒアリングですべて解消）

### 2. 分割ツリー

分割軸: L1 = コンポーネント（処理の段階） / L2 = 責務（テスト単位）

- MVP: 仕様メモ → テストケース表
  - [L1-A] 基盤
    - [001] 例外とデータモデルを定義する
  - [L1-B] 解析（spec_parser）
    - [002] 節の分割と※行・欠落・未知の節を扱う
    - [003] 項目・制約語・ルール・例外行を解析する
  - [L1-C] 導出（derivation）
    - [004] 項目系ケースを導出する
    - [005] ルール系ケースを導出する
    - [006] メッセージを対応付け、derive と要確認の並べ替えを組み立てる
  - [L1-D] 出力（renderer）
    - [007] Markdown 表と要確認リストを出力する
  - [L1-E] 統合（cli）
    - [008] CLI を統合し、ゴールデンテストと決定性テストを通す
  - [L1-F] 仕上げ
    - [009] バージョン・説明・README を更新する

### 3. 葉タスク詳細

| ID | タスク | DoD（要約） | 見積り | 依存 | 確信度 |
|----|--------|-------------|--------|------|--------|
| 001 | 例外とデータモデルを定義する | test_models.py が通り、CASE_KIND_TABLE の7種が導出ルール表どおり | S | - | 🔵 |
| 002 | 節の分割と※行・欠落・未知の節 | サンプルの見出し・節・※行が取れ、欠落／未知の節／節外の行が決まった文言で Issue になる | M | 001 | 🔵 |
| 003 | 項目・制約語・ルール・例外行の解析 | サンプルが AC-002 どおりの Spec になり、解釈できない語・書式に合わない行が Issue になる | M | 002 | 🔵 |
| 004 | 項目系ケースの導出 | TC-001〜011 の事前条件・入力・期待結果（メッセージは引数で受ける）が再現でき、片側制約・制約なし・矛盾を扱える | M | 001 | 🔵 |
| 005 | ルール系ケースの導出 | TC-012〜014 が再現でき、汎用の形・FR-116/117・言い換えを扱える | M | 004 | 🔵 |
| 006 | メッセージ対応・derive・並べ替え | サンプルの derive 結果が14件＋要確認1件で、余った例外行・FR-113・並び順を扱える | M | 003, 005 | 🔵 |
| 007 | Markdown 出力 | ヘッダ・ID 採番・空行・末尾改行・0件時の体裁が PRD 5.4 どおり | S | 001 | 🔵 |
| 008 | CLI 統合・ゴールデン・決定性 | ゴールデンテスト Green、決定性・読めないファイル・寛容方式・引数のテストが通る | M | 006, 007 | 🔵 |
| 009 | バージョン・説明・README | version 0.2.0、description・README 更新、CI 一式が通る | S | 008 | 🔵 |

### 4. 検証結果

- MECE（漏れ・重複なし）: ✅ FR/AC を各タスクに割り当て、AC-001〜015・AC-101〜103 がいずれかのタスクに含まれることを確認。解析（002/003）と導出（004〜006）の境界は「Spec を作るまで／Spec から作るもの」で重複なし
- 依存関係（循環なし・順序が成立）: ✅
- 各葉に DoD あり: ✅（各タスクファイルの Test Strategy）
- 粒度が揃っている: ✅ S×3 / M×6。M の上限を超えるものはなし
- 実行順序（トポロジカル順）: 001 → 002 → 003 → 004 → 005 → 006 → 007 → 008 → 009（004・007 は 001 の後なら 002・003 と並行可）

## Task Dependency Graph

```
001 ─┬─ 002 ── 003 ───────────┐
     ├─ 004 ── 005 ───────────┴─ 006 ─┐
     └─ 007 ──────────────────────────┴─ 008 ── 009
```

| ID | タスク | 依存 | 優先度 | 複雑度 |
|----|--------|------|--------|--------|
| [001](tasks/001-define-errors-and-models.md) | 例外とデータモデルを定義する | - | 1 | low |
| [002](tasks/002-parse-sections-and-issues.md) | 節の分割と※行・欠落・未知の節を扱う | 001 | 2 | medium |
| [003](tasks/003-parse-fields-rules-errors.md) | 項目・制約語・ルール・例外行を解析する | 002 | 2 | medium |
| [004](tasks/004-derive-field-cases.md) | 項目系ケースを導出する | 001 | 2 | medium |
| [005](tasks/005-derive-rule-cases.md) | ルール系ケースを導出する | 004 | 2 | medium |
| [006](tasks/006-match-messages-and-derive.md) | メッセージを対応付け、derive を組み立てる | 003, 005 | 2 | medium |
| [007](tasks/007-render-markdown.md) | Markdown 表と要確認リストを出力する | 001 | 3 | low |
| [008](tasks/008-integrate-cli-golden-test.md) | CLI を統合し、ゴールデンテストを通す | 006, 007 | 2 | medium |
| [009](tasks/009-update-version-and-docs.md) | バージョン・説明・README を更新する | 008 | 4 | low |

## Cross-Plan Dependencies

なし（このリポジトリで最初の Plan）。
