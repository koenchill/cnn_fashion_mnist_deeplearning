#!/usr/bin/env python3
"""Fail CI when OSV-Scanner reports HIGH or CRITICAL vulnerabilities."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_FAIL = frozenset({"HIGH", "CRITICAL"})


def _severity(value: object) -> str:
    if isinstance(value, str):
        return value.strip().upper()
    if isinstance(value, dict):
        for key in ("severity", "max_severity", "level"):
            raw = value.get(key)
            if isinstance(raw, str) and raw.strip():
                return raw.strip().upper()
    return ""


def high_or_critical(payload: object) -> list[tuple[str, str, str]]:
    """Return (package, vuln_id, severity) for HIGH/CRITICAL findings."""
    out: list[tuple[str, str, str]] = []
    if not isinstance(payload, dict):
        return out
    results = payload.get("results")
    if not isinstance(results, list):
        return out
    for result in results:
        if not isinstance(result, dict):
            continue
        packages = result.get("packages")
        if not isinstance(packages, list):
            continue
        for pkg in packages:
            if not isinstance(pkg, dict):
                continue
            name = "unknown"
            package = pkg.get("package")
            if isinstance(package, dict):
                name = str(package.get("name") or package.get("purl") or "unknown")
            vulns = pkg.get("vulnerabilities")
            if isinstance(vulns, list):
                for vuln in vulns:
                    if not isinstance(vuln, dict):
                        continue
                    vid = str(vuln.get("id") or "")
                    sev = _severity(vuln.get("database_specific")) or _severity(
                        vuln.get("severity")
                    )
                    if sev in _FAIL:
                        out.append((name, vid or "unknown", sev))
            groups = pkg.get("groups")
            if isinstance(groups, list):
                for group in groups:
                    if not isinstance(group, dict):
                        continue
                    sev = _severity(group.get("max_severity"))
                    if sev not in _FAIL:
                        continue
                    ids = group.get("ids") or []
                    if isinstance(ids, list) and ids:
                        for vid in ids:
                            out.append((name, str(vid), sev))
                    else:
                        out.append((name, "unknown", sev))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    if not args.report.is_file():
        print(f"OSV report not found: {args.report}", file=sys.stderr)
        return 2
    try:
        payload = json.loads(args.report.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"OSV report is not valid JSON: {exc}", file=sys.stderr)
        return 2
    hits = high_or_critical(payload)
    if hits:
        print("OSV HIGH/CRITICAL findings:", file=sys.stderr)
        for name, vid, sev in hits:
            print(f"  {name}: {vid} ({sev})", file=sys.stderr)
        return 1
    print("No OSV HIGH/CRITICAL findings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
