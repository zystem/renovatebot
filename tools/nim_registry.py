#!/usr/bin/env python3
"""Keeps the table "Nim package name -> GitHub repository" of the preset nim.json.

Renovate has no manager or datasource for nimble. The preset finds
`requires "name == x.y.z"` with a regex manager and looks the versions up as
tags of a GitHub repository (datasource github-tags). Which repository a name
means is in nim.json: one packageRule per name with `overridePackageName`.
This script fills and checks those rules from the registry of Nim packages
(https://github.com/nim-lang/packages, packages.json):

  nim_registry.py add NAME [NAME ...]   add names (their repository from the registry)
  nim_registry.py check                 every rule still points where the registry points

A name that is not in the registry is added with --repo OWNER/REPO (it is
then marked "not in the registry" and `check` leaves it alone). A name whose
registry URL is not a GitHub repository is refused.
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

REGISTRY = "https://raw.githubusercontent.com/nim-lang/packages/master/packages.json"
HEADERS = {"User-Agent": "nim-registry-check/1 (+https://github.com/zystem/renovatebot)"}
PRESET = Path(__file__).resolve().parent.parent / "nim.json"
NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
GITHUB = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$")
MARK = "nim package -> repository"
OWN = "not in the registry"


class Fail(Exception):
    pass


def fetch_registry():
    with urllib.request.urlopen(urllib.request.Request(REGISTRY, headers=HEADERS), timeout=60) as r:
        return json.load(r)


def registry_map(packages):
    """name (lower case) -> OWNER/REPO, following aliases; names with a non-GitHub URL map to None."""
    by = {p["name"].lower(): p for p in packages if isinstance(p, dict) and isinstance(p.get("name"), str)}
    out = {}
    for name, p in by.items():
        seen = set()
        while "alias" in p and p["alias"].lower() in by and name not in seen:
            seen.add(name)
            p = by[p["alias"].lower()]
        m = GITHUB.match(p.get("url", ""))
        out[name] = m.group(1) if m else None
    return out


def rules(preset):
    return [r for r in preset.get("packageRules", []) if MARK in r.get("description", "")]


def rule(name, repo, own):
    return {
        "description": "%s: %s%s" % (MARK, name, " (%s)" % OWN if own else ""),
        "matchDatasources": ["github-tags"],
        "matchDepNames": [name],
        "overridePackageName": repo,
    }


def add(preset, names, reg, repo=None):
    have = {r["matchDepNames"][0].lower() for r in rules(preset)}
    for name in names:
        if not NAME.match(name):
            raise Fail("not a Nim package name: %r" % name)
        if name.lower() in have:
            continue
        if repo:
            if not REPO.match(repo):
                raise Fail("not OWNER/REPO: %r" % repo)
            new = rule(name, repo, own=name.lower() not in reg)
        elif name.lower() not in reg:
            raise Fail("%s is not in the registry; give --repo OWNER/REPO" % name)
        elif reg[name.lower()] is None:
            raise Fail("%s: the registry URL is not a GitHub repository" % name)
        else:
            new = rule(name, reg[name.lower()], own=False)
        preset.setdefault("packageRules", []).append(new)
        have.add(name.lower())
    others = [r for r in preset["packageRules"] if MARK not in r.get("description", "")]
    preset["packageRules"] = others + sorted(rules(preset), key=lambda r: r["matchDepNames"][0].lower())
    return preset


def check(preset, reg):
    wrong = []
    for r in rules(preset):
        name, repo = r["matchDepNames"][0], r["overridePackageName"]
        if OWN in r["description"]:
            continue
        if reg.get(name.lower()) != repo:
            wrong.append("%s: nim.json says %s, the registry says %s" % (name, repo, reg.get(name.lower())))
    return wrong


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("names", nargs="+")
    p.add_argument("--repo", help="OWNER/REPO for a name that is not in the registry (one name only)")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    preset = json.loads(PRESET.read_text(encoding="utf-8"))
    try:
        reg = registry_map(fetch_registry())
        if a.cmd == "add":
            if a.repo and len(a.names) != 1:
                raise Fail("--repo takes one name")
            add(preset, a.names, reg, a.repo)
            PRESET.write_text(json.dumps(preset, indent=2) + "\n", encoding="utf-8")
            print("%d name(s) in the table" % len(rules(preset)))
            return 0
        wrong = check(preset, reg)
    except (Fail, OSError, ValueError) as e:
        print("FAIL: %s" % e, file=sys.stderr)
        return 1
    for w in wrong:
        print("FAIL: %s" % w, file=sys.stderr)
    print("%d name(s) checked, %d wrong" % (len(rules(preset)), len(wrong)))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
