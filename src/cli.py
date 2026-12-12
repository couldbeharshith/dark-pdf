"""Command-line interface for dark-pdf."""

import argparse
import os
import sys
from pathlib import Path

from .pipeline import run_batch
from .planning import collect_inputs, plan_conversions

DEFAULT_WORKERS = min(os.cpu_count() or 1, 4)


def positive_integer(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a positive integer") from None
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert PPTX to PDF or turn PPTX and PDF files into dark PDFs.",
        epilog=('Examples: %(prog)s "slides.pptx" -b | %(prog)s "course notes" -dr'),
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        type=Path,
        metavar="PATH",
        help="PPTX files, PDF files, or folders (default: current folder)",
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--mode",
        choices=("auto", "pdf", "dark", "both"),
        default="auto",
        help=(
            "auto: standard PDFs from PPTX and dark PDFs from PDF (default); "
            "pdf: standard PDFs from PPTX only; dark: dark PDFs from either input; "
            "both: both versions from PPTX and dark PDFs from PDF"
        ),
    )
    for flag, mode, description in (
        ("-a", "auto", "standard PDFs from PPTX and dark PDFs from PDF (default)"),
        ("-p", "pdf", "standard PDFs from PPTX"),
        ("-d", "dark", "dark PDFs"),
        ("-b", "both", "both versions from PPTX and dark PDFs from PDF"),
    ):
        modes.add_argument(
            flag, dest="mode", action="store_const", const=mode, help=description
        )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        help="output folder (default: pdfs/ next to each file or inside each input folder)",
    )
    parser.add_argument(
        "-r", "--recursive", action="store_true", help="include subfolders"
    )
    parser.add_argument(
        "--dpi",
        type=positive_integer,
        default=300,
        help="dark PDF render resolution (default: %(default)s)",
    )
    parser.add_argument(
        "--workers",
        type=positive_integer,
        default=DEFAULT_WORKERS,
        help="maximum dark PDF rendering processes (default: %(default)s)",
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="replace existing outputs"
    )
    args = parser.parse_args(argv)

    try:
        inputs = collect_inputs(
            [path.resolve() for path in args.inputs or [Path.cwd()]],
            args.output_dir.resolve() if args.output_dir else None,
            args.recursive,
        )
        conversions = plan_conversions(inputs, args.mode)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if not conversions:
        parser.print_help(file=sys.stderr)
        parser.exit(
            2,
            f"\n{parser.prog}: error: No supported inputs found for --mode {args.mode}.\n",
        )

    failures = run_batch(conversions, args.dpi, args.workers, args.overwrite)
    if failures:
        print(f"{failures} of {len(conversions)} input files failed.", file=sys.stderr)
    return int(bool(failures))
