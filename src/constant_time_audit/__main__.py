"""CLI: constant-time-audit scan <file|dir> [--format text|json] [--fail-on high|medium|none]"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import Report, audit

SEV = {"low": 1, "medium": 2, "high": 3}


def render_text(reports: list[Report]) -> str:
    lines = []
    total = 0
    for r in reports:
        lines.append(f"constant-time-audit: {r.path} -> {len(r.findings)} finding(s)")
        for f in r.findings:
            lines.append(f"  {f.severity:6} {f.rule} {r.path}:{f.line} {f.message} :: {f.snippet!r}")
            total += 1
    for r in reports:
        for note in r.notes:
            lines.append(f"note: {note}")
    lines.append(f"total: {total} finding(s) across {len(reports)} file(s)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="constant-time-audit")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--fail-on", choices=(*SEV, "none"), default="none")
    args = ap.parse_args(argv)

    if not os.path.exists(args.path):
        print(f"constant-time-audit: error: path does not exist: {args.path}", file=sys.stderr)
        return 2
    targets = []
    if os.path.isdir(args.path):
        for root, _dirs, files in os.walk(args.path):
            for name in files:
                if name.lower().endswith((".c", ".h", ".cpp", ".rs", ".go", ".py", ".java", ".ts", ".js")):
                    targets.append(os.path.join(root, name))
    else:
        targets.append(args.path)

    reports = []
    for target in sorted(targets):
        try:
            with open(target, encoding="utf-8", errors="replace") as fh:
                reports.append(audit(fh.read(), path=target))
        except OSError as exc:
            print(f"constant-time-audit: error: {exc}", file=sys.stderr)
            return 2

    if args.format == "json":
        print(json.dumps([r.as_dict() for r in reports], indent=2, ensure_ascii=False))
    else:
        print(render_text(reports))

    if args.fail_on != "none":
        threshold = SEV[args.fail_on]
        if any(SEV.get(f.severity, 0) >= threshold for r in reports for f in r.findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
