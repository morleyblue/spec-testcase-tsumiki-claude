---
id: "009"
title: "バージョン・説明・README を更新する"
status: pending
priority: 4
dependencies: ["008"]
estimated_complexity: low
---

# Task: バージョン・説明・README を更新する

## Goal

MVP の完成に合わせてバージョンを 0.2.0 に上げ、`--help`・`pyproject.toml` の説明・README を本機能の内容にし、「レビュー前提の下書き」であることを明記する。CI 一式が通る状態で締める。

関連: NFR-203, CON-009 ／ AC-103

## Interfaces

```python
# src/testcase_generator/__init__.py
__version__ = "0.2.0"                        # 🔵 CON-009（pyproject の version と同時に更新）
```

```toml
# pyproject.toml
[project]
version = "0.2.0"                            # 🔵 CON-009
description = "仕様メモ（Markdown）からテストケース表の下書きを生成する CLI"   # 🟡 文言
```

- `build_parser()` の description を本機能の説明にし、「レビュー前提の下書き」を含める 🔵 NFR-203

## Test Strategy

- [ ] `main(["--version"])` の出力に `0.2.0` が含まれる（既存の `test_version_option` は `__version__` を参照しているので、そのまま通ることを確認）
- [ ] `main(["--help"])` の stdout に「レビュー」という語が含まれる（`SystemExit` コード0）
- [ ] `uv run ruff check .` / `uv run ruff format --check .` / `uv run pytest` がすべて成功する
- [ ] `uv run pytest --cov` のカバレッジが 80% 以上（目安。CI では強制しない）

## Implementation Notes

- README に書くこと（PRD 11.3）: 目的、インストール（`uv sync`）、使い方（`uv run testcase-generator examples/spec_sample.md`、`> testcases.md` で保存）、入力書式の要約、出力例、要確認リストの意味、「レビュー前提の下書き」である旨
- `uv sync` で `uv.lock` 内の自パッケージのバージョンが更新されるので、`uv.lock` もコミット対象にする
- 期待ファイル `tests/fixtures/spec_sample_expected.md` は変更しない

## Files

- 変更: src/testcase_generator/__init__.py
- 変更: src/testcase_generator/cli.py（description）
- 変更: pyproject.toml
- 変更: README.md
- 変更: uv.lock
- テスト: tests/test_cli.py
