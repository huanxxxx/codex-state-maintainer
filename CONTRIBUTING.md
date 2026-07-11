# Contributing

Thanks for helping improve Codex State Maintainer.

## Ground Rules

- Preserve user continuity before reducing local state.
- Prefer report-only behavior by default.
- Archive instead of deleting.
- Keep broad state mutation behind the explicit deprecated legacy scope.
- Keep the daemon logs-only.
- Limit retention deletion to validated `codex-state-maintainer-*` directories under `archived_logs`.
- Do not add network calls, telemetry, or credential handling.

## Development Setup

No third-party Python dependencies are required.

```bash
python --version
python tests/smoke_test.py
python -m py_compile scripts/codex_state_maintainer.py tests/smoke_test.py
```

Optional:

```bash
python -m pytest
```

## Pull Request Checklist

- Explain the user-visible behavior change.
- Add or update smoke coverage for behavior changes.
- Keep report mode read-only.
- Confirm logs-only mode does not archive sessions, move worktrees, prune config, or normalize SQLite paths.
- Add containment, symlink, report-only, disabled-retention, and age-boundary tests for retention changes.
- Avoid printing raw local identifiers unless `--details` is used.
- Do not include local `.codex` data, backups, logs, screenshots with private paths, or generated archives.

## Testing With Real Codex State

Prefer fake homes in tests. If you manually test against real Codex state:

1. Start with report mode.
2. Use `--details` only when necessary.
3. Do not paste raw local identifiers into issues or pull requests.
4. Keep backups on your own machine.
