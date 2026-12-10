"""Command-line interface built on argparse."""

import argparse
import sys

from testcase_generator import __version__


class CliError(Exception):
    """An expected error that should be reported to the user."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="testcase-generator",
        description="Python CLI tool.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument("name", nargs="?", default="world", help="name to greet")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        print(f"Hello, {args.name}!")
    except CliError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0
