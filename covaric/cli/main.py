"""Covaric command-line interface.

    covaric generate --model <file> [--strength N] [--format table|csv|json]
    covaric coverage --model <file> [--strength N] [--no-color]
    covaric export   --model <file> [--strength N] --format gherkin|outline|pytest

The model file is the PICT-inspired text format or its JSON equivalent (see
covaric.model.loader).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from typing import List, Optional

from .. import __version__
from ..coverage import full_report, measure
from ..engine import generate
from ..engine.result import TestSet
from ..export import to_gherkin, to_gherkin_outline, to_pytest
from ..model import load


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 1
    try:
        return args.handler(args)
    except (ValueError, FileNotFoundError, KeyError) as exc:
        print(f"covaric: error: {exc}", file=sys.stderr)
        return 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="covaric",
        description="Combinatorial (pairwise / N-way) test design via IPOG.",
    )
    parser.add_argument("--version", action="version", version=f"covaric {__version__}")
    sub = parser.add_subparsers(dest="command")

    # generate
    g = sub.add_parser("generate", help="generate a t-way covering array")
    _add_common(g)
    g.add_argument(
        "--format", choices=["table", "csv", "json"], default="table",
        help="output format for the generated tests (default: table)",
    )
    g.add_argument("--output", "-o", help="write output to a file instead of stdout")
    g.set_defaults(handler=_cmd_generate)

    # coverage
    c = sub.add_parser("coverage", help="generate a suite and report its t-way coverage")
    _add_common(c)
    c.add_argument("--no-color", action="store_true", help="disable ANSI colors in the matrix")
    c.add_argument("--output", "-o", help="write the report to a file instead of stdout")
    c.set_defaults(handler=_cmd_coverage)

    # export
    e = sub.add_parser("export", help="export a suite as test artifacts")
    _add_common(e)
    e.add_argument(
        "--format", choices=["gherkin", "outline", "pytest"], default="gherkin",
        help="artifact format (default: gherkin)",
    )
    e.add_argument("--feature-name", default="Combinatorial test suite")
    e.add_argument("--output", "-o", help="write output to a file instead of stdout")
    e.set_defaults(handler=_cmd_export)

    return parser


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--model", "-m", required=True, help="path to the model file (.txt or .json)")
    p.add_argument("--strength", "-t", type=int, default=2, help="interaction strength t (default: 2)")
    p.add_argument(
        "--seed", action="append", default=[], metavar="P=V,...", dest="seeds",
        help="must-run scenario as comma-separated Param=Value pairs; repeatable, "
             "emitted first in the order given",
    )


def _parse_seeds(seed_specs: List[str]) -> List[dict]:
    seeds: List[dict] = []
    for spec in seed_specs or []:
        assignment: dict = {}
        for pair in spec.split(","):
            pair = pair.strip()
            if not pair:
                continue
            if "=" not in pair:
                raise ValueError(f"bad --seed pair {pair!r}; expected Param=Value")
            key, value = pair.split("=", 1)
            assignment[key.strip()] = value.strip()
        if assignment:
            seeds.append(assignment)
    return seeds


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def _cmd_generate(args) -> int:
    sut = load(args.model)
    testset = generate(sut, args.strength, seeds=_parse_seeds(args.seeds))
    text = _render_tests(testset, args.format)
    _emit(text, args.output)
    if not args.output:
        print(
            f"\n# {len(testset)} tests for {sut.arity} parameters "
            f"(strength {testset.strength}).",
            file=sys.stderr,
        )
    return 0


def _cmd_coverage(args) -> int:
    sut = load(args.model)
    testset = generate(sut, args.strength, seeds=_parse_seeds(args.seeds))
    color = (not args.no_color) and (args.output is None) and sys.stdout.isatty()
    report = full_report(sut, list(testset), args.strength, color=color)
    _emit(report + "\n", args.output)
    return 0


def _cmd_export(args) -> int:
    sut = load(args.model)
    testset = generate(sut, args.strength, seeds=_parse_seeds(args.seeds))
    if args.format == "gherkin":
        text = to_gherkin(testset, args.feature_name)
    elif args.format == "outline":
        text = to_gherkin_outline(testset, args.feature_name)
    else:
        text = to_pytest(testset)
    _emit(text, args.output)
    return 0


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------
def _render_tests(testset: TestSet, fmt: str) -> str:
    header = testset.header
    rows = testset.rows()
    if fmt == "json":
        return json.dumps([dict(t) for t in testset], indent=2)
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        return buf.getvalue()
    return _ascii_table(header, rows)


def _ascii_table(header: List[str], rows: List[List[str]]) -> str:
    widths = [
        max(len(header[c]), *(len(r[c]) for r in rows)) if rows else len(header[c])
        for c in range(len(header))
    ]
    index_w = max(len("#"), len(str(len(rows))))

    def fmt_row(idx: str, cells: List[str]) -> str:
        body = " | ".join(cells[c].ljust(widths[c]) for c in range(len(cells)))
        return f"{idx.rjust(index_w)} | {body}"

    sep = "-" * index_w + "-+-" + "-+-".join("-" * w for w in widths)
    lines = [fmt_row("#", header), sep]
    for i, r in enumerate(rows, start=1):
        lines.append(fmt_row(str(i), r))
    return "\n".join(lines)


def _emit(text: str, output: Optional[str]) -> None:
    if output:
        with open(output, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text if text.endswith("\n") else text + "\n")
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
