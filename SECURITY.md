# Security policy

## Report a vulnerability

Use GitHub's private report: <https://github.com/zystem/renovatebot/security/advisories/new>
("Security" tab, "Report a vulnerability"). Please do not open a public issue.
You get an answer in 7 days.

A vulnerability here is anything that lets a repository's content (a
`renovate.json`, a branch, a dependency) run a command in the scheduled job
other than `tools/nim_sha.py`, reveals the App's key or token, gives the job
more permissions than the workflow says, or lets `nim_sha.py` write a SHA-256
it did not check against the value nim-lang.org publishes.

## What protects what

- The App's private key is one repository secret; the job turns it into a
  token that lives 1 hour. The workflow runs only on a schedule and on the
  button, never on a pull request, so no code from a pull request runs with
  the key.
- `allowedCommands` in `renovate-global.json` allows exactly one command; a
  repository cannot add its own (`postUpgradeTasks` commands must match it).
  No shell executor.
- Every action is pinned by commit hash, the Renovate image by version and
  digest.

## Supported versions

Only `main`; there are no releases.
