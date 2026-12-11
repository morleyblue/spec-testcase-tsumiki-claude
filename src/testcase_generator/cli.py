"""argparse による CLI。読み込み → 解析 → 導出 → 出力をつなぐ。"""

import argparse
import sys
from pathlib import Path

from testcase_generator import __version__
from testcase_generator.derivation import derive
from testcase_generator.errors import SpecReadError, TestcaseGeneratorError
from testcase_generator.renderer import render
from testcase_generator.spec_parser import parse_spec

DESCRIPTION = (
    "仕様メモ（Markdown）からテストケース表の下書きを生成し、stdout に出力します。"
    "出力はレビュー前提の下書きです。必ず人が確認・修正してから使ってください。"
)


# 🔵 Intent: FR-025/109/110 位置引数 spec と --version。引数エラーは argparse 標準
#    （終了コード2）に任せる。説明文に「レビュー前提の下書き」を含める（NFR-203）。
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="testcase-generator",
        description=DESCRIPTION,
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument("spec", help="仕様メモ（Markdown、UTF-8）のパス")
    return parser


# 🔵 Intent: FR-102 UTF-8 で読む。存在しない・ディレクトリ・権限なし（OSError）と
#    UTF-8 でない（UnicodeDecodeError）は SpecReadError にまとめる。
def read_spec(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise SpecReadError(path) from e


# 🔵 Intent: CON-004/FR-026 終了コードを返す。想定内のエラーは stderr に1行出して1。
#    出力の文字コード・改行は環境に任せる（dev-impl 008 で確定。対象は Linux）。
def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = read_spec(args.spec)
    except TestcaseGeneratorError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    sys.stdout.write(render(derive(parse_spec(text))))
    return 0
