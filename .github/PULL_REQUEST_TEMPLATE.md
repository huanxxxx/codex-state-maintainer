# Pull Request

## Summary

What changed?

## Safety

- [ ] Report mode remains read-only.
- [ ] Full apply mode remains backup-first and archive-only.
- [ ] Logs-only mode does not archive sessions, move worktrees, prune config, or normalize SQLite paths.
- [ ] The daemon remains logs-only.
- [ ] No telemetry, network calls, or credential handling were added.
- [ ] Normal output avoids raw local identifiers unless `--details` is used.

## Verification

```text
python tests/smoke_test.py
python -m py_compile scripts/codex_state_maintainer.py tests/smoke_test.py
```

## Notes

Any remaining risks or follow-up work?
