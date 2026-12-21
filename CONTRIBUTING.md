# Contributing

- Every commit has a `Signed-off-by:` line (`git commit -s`); the `dco` check
  reads it. Commits of bots (author ending in `[bot]`) are exempt.
- Every action is pinned by its full commit hash with a `# vX.Y.Z` comment.
- Logic goes into Python in `tools/`, run with `python3 -I`, with tests in
  `tests/`:

```
python3 -I tools/run_tests.py --junit build/junit/tools.xml
python3 -I tools/junit_check.py build/junit tools
```

- A new command for `postUpgradeTasks` needs its own line in
  `allowedCommands`, a test, and a line in SECURITY.md.
