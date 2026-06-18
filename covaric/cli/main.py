"""Covaric command-line interface.

    covaric generate --model <file> [--strength N] [--format table|csv|json]
    covaric coverage --model <file> [--strength N] [--no-color]
    covaric export   --model <file> [--strength N] --format gherkin|outline|pytest

A model source is one of: a local ``--model`` file (PICT-inspired text or JSON,
see covaric.model.loader), or a model saved in a remote Covaric server —
``--remote "Project/Model"`` or ``--model-id <id>`` — which also supplies that
model's saved strength, must-run seeds, and workflow. Browse the server with:

    covaric projects [--server URL]
    covaric models --project <name|id> [--server URL]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from typing import List, NamedTuple, Optional

from .. import __version__
from ..coverage import full_report, measure
from ..engine import generate
from ..engine.result import TestSet
from ..export import to_gherkin, to_gherkin_outline, to_pytest
from ..model import from_text, load
from ..model.sut import SystemUnderTest
from .remote import DEFAULT_SERVER, RemoteClient, RemoteError


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 1
    try:
        return args.handler(args)
    except (ValueError, FileNotFoundError, KeyError, RemoteError) as exc:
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

    # projects (remote)
    pj = sub.add_parser("projects", help="list projects saved on a remote Covaric server")
    _add_server(pj)
    pj.add_argument("--json", action="store_true", help="output raw JSON instead of a table")
    pj.set_defaults(handler=_cmd_projects)

    # models (remote)
    md = sub.add_parser("models", help="list a project's saved models on a remote server")
    _add_server(md)
    md.add_argument("--project", "-p", required=True, help="project name or id")
    md.add_argument("--json", action="store_true", help="output raw JSON instead of a table")
    md.set_defaults(handler=_cmd_models)

    return parser


def _add_server(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--server", default=DEFAULT_SERVER,
        help=f"Covaric API base URL (default: {DEFAULT_SERVER}; or set COVARIC_API)",
    )


def _add_common(p: argparse.ArgumentParser) -> None:
    # Model source: exactly one of a local file, a remote name path, or a remote id.
    p.add_argument("--model", "-m", help="path to a local model file (.txt or .json)")
    p.add_argument(
        "--remote", "-R", metavar="PROJECT/MODEL",
        help="load a model saved on the server by 'Project/Model' name",
    )
    p.add_argument("--model-id", help="load a model saved on the server by its id")
    _add_server(p)
    p.add_argument(
        "--strength", "-t", type=int, default=None,
        help="interaction strength t (default: 2, or the model's saved strength when remote)",
    )
    p.add_argument(
        "--seed", action="append", default=[], metavar="P=V,...", dest="seeds",
        help="must-run scenario as comma-separated Param=Value pairs; repeatable, "
             "emitted first in the order given. Overrides a remote model's saved seeds.",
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
# Model source resolution (local file or remote saved model)
# ---------------------------------------------------------------------------
class Source(NamedTuple):
    sut: SystemUnderTest
    strength: int
    seeds: list
    workflow: list
    label: str


def _resolve_source(args) -> Source:
    """Resolve the model source: exactly one of --model / --remote / --model-id.

    A remote model also supplies its saved strength, must-run seeds, and
    workflow; an explicit ``--strength`` or ``--seed`` on the command line
    overrides those.
    """
    model_id = getattr(args, "model_id", None)
    chosen = [bool(args.model), bool(args.remote), bool(model_id)]
    if sum(chosen) != 1:
        raise ValueError(
            "specify exactly one model source: --model <file>, "
            "--remote <Project/Model>, or --model-id <id>"
        )
    if args.model:
        sut = load(args.model)
        strength = args.strength if args.strength is not None else 2
        return Source(sut, strength, _parse_seeds(args.seeds), [], args.model)

    client = RemoteClient(args.server)
    model = client.resolve_model(remote=args.remote, model_id=model_id)
    sut = from_text(model.get("model_text") or "")
    strength = args.strength if args.strength is not None else int(model.get("strength", 2))
    seeds = _parse_seeds(args.seeds) if args.seeds else list(model.get("seeds", []))
    label = f"{model.get('name', 'model')} @ {client.base}"
    return Source(sut, strength, seeds, list(model.get("workflow", [])), label)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def _cmd_generate(args) -> int:
    src = _resolve_source(args)
    testset = generate(src.sut, src.strength, seeds=src.seeds)
    text = _render_tests(testset, args.format)
    _emit(text, args.output)
    if not args.output:
        seeded = f", {len(src.seeds)} must-run" if src.seeds else ""
        print(
            f"\n# {len(testset)} tests for {src.sut.arity} parameters "
            f"(strength {testset.strength}{seeded}) — {src.label}.",
            file=sys.stderr,
        )
    return 0


def _cmd_coverage(args) -> int:
    src = _resolve_source(args)
    testset = generate(src.sut, src.strength, seeds=src.seeds)
    color = (not args.no_color) and (args.output is None) and sys.stdout.isatty()
    report = full_report(src.sut, list(testset), src.strength, color=color)
    _emit(report + "\n", args.output)
    return 0


def _cmd_export(args) -> int:
    src = _resolve_source(args)
    testset = generate(src.sut, src.strength, seeds=src.seeds)
    if args.format == "gherkin":
        text = to_gherkin(testset, args.feature_name, workflow=src.workflow)
    elif args.format == "outline":
        text = to_gherkin_outline(testset, args.feature_name, workflow=src.workflow)
    else:
        text = to_pytest(testset)
    _emit(text, args.output)
    return 0


def _cmd_projects(args) -> int:
    projects = RemoteClient(args.server).list_projects()
    if args.json:
        _emit(json.dumps(projects, indent=2), None)
        return 0
    if not projects:
        print("No projects found.", file=sys.stderr)
        return 0
    rows = [(p["name"], str(p.get("model_count", 0)), p["id"]) for p in projects]
    print(_simple_table(["PROJECT", "MODELS", "ID"], rows))
    return 0


def _cmd_models(args) -> int:
    client = RemoteClient(args.server)
    project = client.resolve_project(args.project)
    models = client.list_models(project["id"])
    if args.json:
        _emit(json.dumps(models, indent=2), None)
        return 0
    if not models:
        print(f"No models in {project['name']!r}.", file=sys.stderr)
        return 0
    rows = [
        (m["name"], str(m.get("strength", 2)), str(len(m.get("seeds", []))), m["id"])
        for m in models
    ]
    print(_simple_table(["MODEL", "t", "SEEDS", "ID"], rows))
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


def _simple_table(header: List[str], rows: List[tuple]) -> str:
    cols = len(header)
    widths = [
        max(len(header[c]), *(len(r[c]) for r in rows)) if rows else len(header[c])
        for c in range(cols)
    ]

    def fmt(cells) -> str:
        return "  ".join(str(cells[c]).ljust(widths[c]) for c in range(cols))

    lines = [fmt(header), "  ".join("-" * w for w in widths)]
    lines.extend(fmt(r) for r in rows)
    return "\n".join(lines)


def _emit(text: str, output: Optional[str]) -> None:
    if output:
        with open(output, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text if text.endswith("\n") else text + "\n")
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
