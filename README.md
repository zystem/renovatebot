# zystem/renovatebot

Self-hosted [Renovate](https://github.com/renovatebot/renovate) for the
repositories of zystem: one scheduled GitHub Actions workflow and a GitHub
App, instead of the hosted Mend app. It exists for one thing the hosted
app cannot do: run a command of ours in the branch of an update. Here that
command puts the right `NIM_SHA256` next to a new `NIM_VERSION` in a
Dockerfile, so a Nim update is one green pull request instead of a red one.

**Use it** for a repository of zystem that is on Renovate (the Nim projects;
the others use Dependabot). This repository is **private** (set by the owner
on 2026-12-21): its Actions logs and the run's report name every repository
Renovate processes, private ones among them, so they are not public. The App
is installed on all repositories of zystem; `autodiscoverFilter` decides which
ones Renovate touches.

```
schedule (every 4 h) / button
        │
        ▼
.github/workflows/renovate.yml  (this repository)
  ├─ actions/create-github-app-token  ── App "zystem-renovatebot" ──▶ a 1-hour token
  ├─ renovatebot/github-action  ── docker ghcr.io/renovatebot/renovate:<version>@<digest>
  │     renovate-global.json: autodiscover + autodiscoverFilter,
  │     allowedCommands = tools/nim_sha.py only (mounted read-only),
  │     reportType file → /tmp/renovate-report/report.json
  │     │
  │     ▼
  │   each repository in the filter that has a renovate.json
  │     └─ branch renovatebot/…, pull request; for nim-lang/Nim also
  │        python3 -I /opt/zystem-tools/nim_sha.py in that branch
  └─ tools/check_report.py report.json → JUnit; the job fails when no
     repository was processed or an error was recorded
```

Only outgoing requests (GitHub API, registries, nim-lang.org): no webhook, no
public endpoint. A click in the Dependency Dashboard takes effect at the next
run (at most 4 hours, or press "Run workflow").

## Bring a repository in

1. The repository has a `renovate.json` (Renovate runs only where one exists:
   `requireConfig: required`, no onboarding pull request). For a Nim project
   it is:

   ```json
   {
     "$schema": "https://docs.renovatebot.com/renovate-schema.json",
     "extends": ["config:best-practices", "github>zystem/renovatebot:nim"]
   }
   ```

   plus the project's own rules, if any. The preset is read from this private
   repository with the App's token, so only this Renovate can use it (the
   hosted Mend app cannot).
2. Add it to `autodiscoverFilter` in [`renovate-global.json`](renovate-global.json)
   (a pull request here).
3. The App already reaches every repository of zystem (it is installed on
   all of them); nothing to do there.
4. Remove the hosted Mend app from it (Settings → Applications → Renovate →
   Configure), or there are two bots and two Dependency Dashboards.
5. Watch the first run: the Dependency Dashboard issue appears and the first
   pull requests come from `renovatebot/…` branches.

## The preset for Nim projects: nim.json

[`nim.json`](nim.json) holds what every Nim project needs, in one place:

| What | How |
|---|---|
| The Nim version in workflows (`nim-version: "2.2.4"`) and Dockerfiles (`ARG NIM_VERSION=2.2.4`) | regex managers, one grouped pull request "Nim"; the `NIM_SHA256` by `tools/nim_sha.py` |
| Dependencies by URL and tag (`requires "https://github.com/o/r#v1.2.3"`) | regex manager, github-tags of that repository |
| Dependencies pinned by name (`requires "yyjson == 1.0.0"`) | regex manager; the repository of each name is a `packageRule` with `overridePackageName`, filled from the [registry of Nim packages](https://github.com/nim-lang/packages) by `tools/nim_registry.py` |
| The runner label | kept (`ubuntu-24.04` is a decision, not an update) |

A minimum (`requires "zippy >= 0.10.0"`, `requires "nim >= 2.2.4"`) is the
project's decision and is not touched; only exact pins (`==`) get pull
requests.

A new package name used with `==`:

```
python3 -I tools/nim_registry.py add NAME            # its repository from the registry
python3 -I tools/nim_registry.py add NAME --repo OWNER/REPO   # not in the registry
python3 -I tools/nim_registry.py check               # CI runs it on every change
```

A name that is not in the table is looked up as a repository called NAME and
shows as a lookup failure in the Dependency Dashboard, not silently skipped.
`bearssl` is left out on purpose: the registry points at status-im/nim-bearssl,
while zystem uses its own fork with four-number tags.

Run on 2026-12-21: Renovate 45.47.1 with `platform=local` (lookup only, no
writes) on a copy of imagepin with this preset found:

```
imagepin.nimble  zystem/nim-kubeclient  v0.2.0 -> v0.5.1
imagepin.nimble  yyjson                 1.0.0  -> 1.0.1
imagepin.nimble  promlite               0.2.0  -> 0.3.3
imagepin.nimble  unittest2              0.3.0  -> (none)
```

## The Nim SHA-256

[`tools/nim_sha.py`](tools/nim_sha.py) runs (as a `postUpgradeTasks` command of
the pull requests of `nim-lang/Nim`) in the repository's branch. For every
`Dockerfile*` with one `ARG NIM_VERSION=x.y.z` and one `ARG NIM_SHA256=<64 hex>`
it downloads `nim-x.y.z-linux_x64.tar.xz.sha256` and the archive from
nim-lang.org, computes the SHA-256 of the archive, and writes it only when it
equals the published value. A mismatch, a failed download, or a
`NIM_VERSION` without a `NIM_SHA256` fails the task: Renovate shows the
failure on the pull request and nothing is guessed.

Run on 2026-12-21, on this machine, on a Dockerfile with
`ARG NIM_VERSION=2.4.2` and a wrong SHA (the same in the pinned Renovate image,
after `install-tool python`):

```
$ python3 -I tools/nim_sha.py
tools/fuzz/Dockerfile: NIM_SHA256 changed
$ grep NIM_SHA256 tools/fuzz/Dockerfile
ARG NIM_SHA256=0ee5b16e81852a956d4fddb4aa44b5958c645c992132fa43be45f489573ee325
$ python3 -I tools/nim_sha.py
tools/fuzz/Dockerfile: NIM_SHA256 same
```

The value is the one imagepin's Dockerfile already carries for Nim 2.4.2.

## Set it up

[docs/github-app.md](docs/github-app.md): create the App, its key and the
four settings of this repository. Only the owner can create the App and its
key.

## What was run, and what was not (2026-12-24)

- Run: the tests of `tools/` (JUnit XML); `tools/nim_sha.py` against
  nim-lang.org, on this machine and inside the pinned Renovate image;
  `renovate-config-validator --strict` (the pinned image) on both configs;
  actionlint v1.7.12.
- Run for real (2026-12-21, run 50879049455): Renovate found
  zystem/nim-posixglob and zystem/renovatebot, extracted 21 and 19
  dependencies, and created a Dependency Dashboard in each.
- Run for real (2026-12-21, run 50887909875): `tools/check_report.py` on the
  report of that run: ok, nim-posixglob and renovatebot onboarded.
- Run for real (reported by the nim-posixglob session, 2026-12-24): the preset
  `github>zystem/renovatebot:nim` was read from this private repository with the
  App's token. Renovate saw zystem/ci v0.1.2 and Nim 2.2.4 -> 2.4.4 in
  nim-posixglob (two workflow files and a Dockerfile) and a pull request of
  its own, zystem-ci v0.1.2 in renovatebot (#7), was merged.
- Not run: Renovate's `installTools` for python and `nim_sha.py` inside a
  real run (the Nim 2.4.4 pull request of nim-posixglob waits for the
  schedule, Mondays before 06:00 UTC, 2026-12-28).
- Seen, not understood for certain: with the hosted Mend app still on a
  repository, a pull request of the Mend app showed in the dashboard as
  "PR Edited (Blocked)" (nim-posixglob #22). The likely cause is that the two
  Renovates take each other's commits for a manual edit; removing the hosted
  app is the step that settles it.

## Files

| File | What |
|---|---|
| [`.github/workflows/renovate.yml`](.github/workflows/renovate.yml) | the scheduled run |
| [`renovate-global.json`](renovate-global.json) | the global config: which repositories, the allowed command, the Nim rule |
| [`renovate.json`](renovate.json) | this repository's own config (Renovate updates its actions and its own image) |
| [`nim.json`](nim.json) | the preset for Nim projects (`github>zystem/renovatebot:nim`) |
| [`tools/nim_registry.py`](tools/nim_registry.py) | the name -> repository table of `nim.json` |
| [`tools/nim_sha.py`](tools/nim_sha.py) | the NIM_SHA256 helper |
| [`tools/check_report.py`](tools/check_report.py) | the verdict of a run, from Renovate's report |
| [`docs/github-app.md`](docs/github-app.md) | setting up the App |

This repository is updated by its own Renovate, not by Dependabot: the Renovate
image is pinned by version and digest in the workflow, which only Renovate's
own regex manager can move.

License: MIT ([LICENSE](LICENSE)). Renovate itself is AGPL-3.0; it is run
unchanged from its image.
