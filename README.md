# testcase-generator

Python 製 CLI ツール（argparse）。

## セットアップ

[uv](https://docs.astral.sh/uv/) が必要です。

```bash
uv sync
```

## 使い方

```bash
uv run testcase-generator --help
uv run testcase-generator Alice
```

## 開発

```bash
uv run pytest            # テスト
uv run ruff check .      # Lint
uv run ruff format .     # フォーマット
```
