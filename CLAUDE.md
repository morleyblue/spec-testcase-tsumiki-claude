# Project Overview

Python 3.12+ と argparse で作る CLI ツール。依存管理は uv、ビルドは hatchling を使う。詳細は docs/dev/context.md を参照する。

## Development Commands

- 依存インストール: `uv sync`
- 実行: `uv run testcase-generator --help`
- テスト: `uv run pytest`
- Lint: `uv run ruff check .`
- フォーマット: `uv run ruff format .`
- ビルド: `uv build`

## Code Style

- 命名は snake_case（変数・関数・モジュール）、PascalCase（クラス）、UPPER_SNAKE（定数）にする。
- 想定内のエラーはカスタム例外で送出し、`main()` で捕捉して stderr に出力し非0を返す。
- 公開関数には型ヒントを付ける。

## Project Rules

- コードは `src/testcase_generator/` に置く（src レイアウト）。
- CLI 引数解析は `cli.py` の argparse に集約し、処理ロジックは別モジュールに分ける。
- `main(argv)` は終了コードを返し、`sys.exit` はエントリポイントでのみ呼ぶ。
- 結果は stdout、エラー・診断は stderr に出す。
- 実行時依存は追加しない方針にする（標準ライブラリを優先）。追加が必要なら `uv add` を使う。
- テストは `tests/test_<module>.py` に pytest で書く。新機能には主要パスのテストを書く。
- コミット前に `uv run ruff check .` / `uv run ruff format .` / `uv run pytest` を通す。
- CI（GitHub Actions）は Lint・フォーマット確認・テストを実行する。CI を壊さない。

## Language

日本語でコミュニケーションする。
