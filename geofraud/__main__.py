"""Command-line entry point: python -m geofraud [--output-dir outputs] [--sql]."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from geofraud.report import emit_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the GeoTech account-takeover analysis (Parts 1 and 2). "
            "Prints a deterministic evidence report."
        )
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="write CSV evidence tables to this directory",
    )
    parser.add_argument(
        "--sql",
        action="store_true",
        help="print only the shared-device SQL result",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help=(
            "directory containing the case CSV tables and reference snapshots "
            "(default: data/)"
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    emit_report(
        output_dir=args.output_dir,
        sql_only=args.sql,
        data_dir=args.data_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
