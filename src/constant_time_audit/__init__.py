"""constant-time-audit: static heuristic auditor for timing side channels in
crypto code. Zero dependency, language-agnostic line scanner with named rules.

Honest scope: heuristics flag review candidates, not proofs. A green result
means "no known pattern matched", never "this code is constant time".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Finding:
    rule: str
    line: int
    message: str
    snippet: str
    severity: str

    def as_dict(self) -> dict:
        return {"rule": self.rule, "line": self.line, "message": self.message,
                "snippet": self.snippet, "severity": self.severity}


@dataclass
class Report:
    path: str
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"path": self.path, "count": len(self.findings),
                "findings": [f.as_dict() for f in self.findings], "notes": self.notes}


# (id, regex, message, severity) — applied per line to a single line of source.
RULES: list[tuple[str, re.Pattern[str], str, str]] = [
    ("CTA001", re.compile(r"\bif\s*\(?[^)\n]*(key|secret|password|token|signature|mac|nonce|cipher)", re.I),
     "branch on secret-derived value", "high"),
    ("CTA002", re.compile(r"\b(if|while|for)\b.{0,60}\b(key|secret|password|token|signature|mac)\b.{0,40}(==|!=|<|>)", re.I),
     "data-dependent branch over secret", "high"),
    ("CTA003", re.compile(r"\[\s*(key|secret|password|token|signature|mac|index|idx)\s*\]", re.I),
     "secret-dependent table lookup (cache timing)", "medium"),
    ("CTA004", re.compile(r"\bmemcmp\s*\(|\bstrcmp\s*\(|\b==\s*(mac|tag|signature)", re.I),
     "early-exit comparison on authentication tag", "high"),
    ("CTA005", re.compile(r"\breturn\b.{0,40}\b(if|when)\b", re.I),
     "early return may leak length/position", "medium"),
]


def audit(text: str, *, path: str = "<src>") -> Report:
    report = Report(path=path)
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "#", "/*", "*")):
            continue
        for rid, pattern, message, severity in RULES:
            if pattern.search(line):
                report.findings.append(Finding(
                    rule=rid, line=lineno, message=message,
                    snippet=stripped[:120], severity=severity,
                ))
    report.findings.sort(key=lambda f: (f.line, f.rule))
    if not report.findings:
        report.notes.append("no pattern matched; this is NOT proof of constant-time behaviour")
    else:
        report.notes.append(
            "heuristic review candidates only: constant-time code may legitimately "
            "match these patterns, and non-constant code may evade them"
        )
    return report
