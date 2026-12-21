#!/usr/bin/env python3
"""The verdict of a Renovate run, from Renovate's own report (reportType: file).

  check_report.py REPORT.json --junit FILE

The report has `repositories` (one entry per repository Renovate processed,
with its `status` and `problems`) and `problems` of the whole run. The run
fails when:

- no repository was processed (an App without repository access, a filter
  that matches nothing: the run did nothing, which must not look green);
- a problem of level error or fatal (Bunyan level 50 or more) is recorded,
  for the run or for a repository;
- a repository's status is not one of the statuses of a finished repository.

Warnings (level 40) are printed and counted, not failed. The JUnit file has
one test case per repository and one for the run itself.
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True

ERROR = 50
WARN = 40
# ProcessStatus of renovate 45.47.1 (lib/workers/repository/result.ts) without "unknown"
FINISHED = {"onboarded", "activated", "onboarding", "disabled"}


def problems_at(items, level):
    return [p for p in items or [] if isinstance(p, dict) and isinstance(p.get("level"), int) and p["level"] >= level]


def message(p):
    return "%s (level %s)" % (p.get("msg", "?"), p.get("level"))


def verdict(report):
    """Returns (cases, failed): cases are (name, failure message or None, notes)."""
    if not isinstance(report, dict) or not isinstance(report.get("repositories"), dict):
        return [("run", "the report has no repositories object", [])], True
    cases = []
    run_errors = problems_at(report.get("problems"), ERROR)
    run_warnings = [p for p in problems_at(report.get("problems"), WARN) if p not in run_errors]
    repos = report["repositories"]
    if not repos:
        cases.append(("run", "no repository was processed", []))
    elif run_errors:
        cases.append(("run", "; ".join(message(p) for p in run_errors), []))
    else:
        cases.append(("run", None, ["%d warning(s)" % len(run_warnings)] if run_warnings else []))
    for name in sorted(repos):
        r = repos[name] if isinstance(repos[name], dict) else {}
        status = r.get("status")
        errors = problems_at(r.get("problems"), ERROR)
        notes = ["status %s" % status, "%d branch(es)" % len(r.get("branches") or [])]
        warnings = [p for p in problems_at(r.get("problems"), WARN) if p not in errors]
        if warnings:
            notes.append("%d warning(s)" % len(warnings))
        if errors:
            cases.append((name, "; ".join(message(p) for p in errors), notes))
        elif status not in FINISHED:
            cases.append((name, "status %r is not a finished status" % status, notes))
        else:
            cases.append((name, None, notes))
    return cases, any(c[1] for c in cases)


def write_junit(cases, path):
    suite = ET.Element("testsuite", name="renovate-run", tests=str(len(cases)),
                       failures=str(sum(1 for c in cases if c[1])))
    for name, failure, notes in cases:
        case = ET.SubElement(suite, "testcase", classname="renovate", name=name)
        if notes:
            ET.SubElement(case, "system-out").text = ", ".join(notes)
        if failure:
            ET.SubElement(case, "failure", message=failure)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--junit", required=True)
    a = ap.parse_args(argv)
    try:
        report = json.loads(Path(a.report).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        cases, failed = [("run", "no readable report: %s" % e, [])], True
    else:
        cases, failed = verdict(report)
    write_junit(cases, a.junit)
    for name, failure, notes in cases:
        print("%-4s %s%s" % ("FAIL" if failure else "ok", name,
                              (": " + failure) if failure else (" (" + ", ".join(notes) + ")" if notes else "")))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
