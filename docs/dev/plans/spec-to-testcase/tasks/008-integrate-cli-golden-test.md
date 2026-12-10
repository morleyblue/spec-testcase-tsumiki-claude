---
id: "008"
title: "CLI を統合し、ゴールデンテストと決定性テストを通す"
status: pending
priority: 2
dependencies: ["006", "007"]
estimated_complexity: medium
---

# Task: CLI を統合し、ゴールデンテストと決定性テストを通す

## Goal

`cli.py` の仮の挨拶処理を、読み込み → 解析 → 導出 → 出力の流れに置き換え、MVP の合格基準であるゴールデンテスト（AC-001）を Green にする。読めないファイル・寛容方式・引数・決定性のテストもそろえる。

関連: FR-025〜027, FR-101, FR-102, FR-109, FR-110, FR-201, FR-401〜403, NFR-001, NFR-201 ／ AC-001, AC-012〜015, AC-101, AC-102

## Interfaces

```python
# src/testcase_generator/cli.py（置き換え）
def build_parser() -> argparse.ArgumentParser: ...   # 🔵 FR-025/109/110 位置引数 spec、--version
def read_spec(path: str) -> str: ...                 # 🔵 FR-102
    # Path(path).read_text(encoding="utf-8")。OSError / UnicodeDecodeError → raise SpecReadError(path) from e
def main(argv: list[str] | None = None) -> int: ...  # 🔵 CON-004
    # args = build_parser().parse_args(argv)
    # try: text = read_spec(args.spec)
    # except TestcaseGeneratorError as e: print(f"error: {e}", file=sys.stderr); return 1
    # sys.stdout.write(render(derive(parse_spec(text)))); return 0
```

- `CliError` を削除し `TestcaseGeneratorError` に置き換える（FR-026） 🔵
- `__main__.py` と `pyproject.toml` の `project.scripts` は変更しない（`sys.exit` はエントリポイントのみ） 🔵
- 期待ファイル `tests/fixtures/spec_sample_expected.md` を作る: [AC-001](../acceptance-criteria.md) の正解出力（表＋空行＋`**要確認事項**`＋1件）を一字一句写し、UTF-8・LF・末尾改行1つ。**以後変更しない**（CON-008）🔵

## Test Strategy

- [ ] ゴールデン: `main([<repo>/examples/spec_sample.md])` が 0 を返し、stdout が期待ファイルの内容とバイト単位で一致、stderr が空（AC-001）
- [ ] subprocess で `python -m testcase_generator examples/spec_sample.md` を実行しても、終了コード0で stdout が期待ファイルと一致
- [ ] 決定性: サンプルと、書式違反を含む仕様メモ（tmp_path）をそれぞれ3回実行して stdout が完全一致（AC-015）
- [ ] 存在しないパス → 戻り値1、stderr が `error: 仕様メモを読み込めません: <path>\n`、stdout が空
- [ ] UTF-8 でないファイル（例: Shift_JIS で書いた tmp_path のファイル）とディレクトリのパス → 戻り値1、同じ形式の stderr、stdout 空、トレースバックなし
- [ ] 書式違反（`最大100文字s`・`## 備考`・節の欠落）を含む仕様メモ → 戻り値0、stderr 空、stdout の要確認に違反の文言が入る（AC-012）
- [ ] 引数なし → `SystemExit` のコード2（AC-014）
- [ ] `--version` → `SystemExit` のコード0、stdout にバージョン（既存テストを維持）

## Implementation Notes

- 参照: 既存 [src/testcase_generator/cli.py](../../../../../src/testcase_generator/cli.py)、[tests/test_cli.py](../../../../../tests/test_cli.py)
- 挨拶テスト2件（`test_main_default_greeting` / `test_main_with_name`）は削除し、`test_version_option` は残す（CON-010）
- パスは `Path(__file__).resolve().parents[1]` からリポジトリルートを求めて組み立てる（実行ディレクトリに依存しない）
- 期待ファイルを読むときは `read_text(encoding="utf-8")`、比較は文字列で完全一致（`strip()` しない）
- もしゴールデンテストが落ちたら、期待ファイルではなく実装を直す（CON-008、「実装後に比べ直さない」）

## Files

- 変更: src/testcase_generator/cli.py
- 新規: tests/fixtures/spec_sample_expected.md
- テスト: tests/test_cli.py
