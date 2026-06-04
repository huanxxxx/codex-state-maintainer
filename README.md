# Codex State Maintainer

![Codex State Maintainer cover](assets/codex-state-maintainer-cover.png)

Safe, backup-first maintenance for local Codex state.

Codex State Maintainer helps heavy Codex users inspect and clean local state without losing continuity. It is intentionally conservative: report mode is read-only, apply mode archives instead of deleting, and the resident daemon is logs-only.

## Why This Matters

Long-running AI coding workflows accumulate state quickly: chat sessions, SQLite logs, worktrees, project entries, and handoff material all grow over time. That state is useful, but unmanaged growth can make local tooling slower, harder to inspect, and harder to resume safely.

Codex State Maintainer gives maintainers a small, auditable control surface for that problem. It separates inspection from mutation, keeps full maintenance backup-first, and keeps the resident daemon limited to log rotation. The goal is not to erase history; it is to keep active work fast while preserving enough context to recover.

## What It Does

- Reports local Codex state size and maintenance candidates.
- Archives old non-pinned sessions instead of deleting them.
- Creates metadata backups before full apply mode.
- Moves stale worktrees out of the hot path.
- Rotates large `logs_*.sqlite*` files and `log/codex-tui.log`.
- Prunes missing or temporary project entries from `config.toml`.
- Normalizes Windows extended paths in local SQLite text fields.
- Reports heavy Node/dev processes without killing them.

## Safety Model

Default mode is read-only and pseudonymous. It does not write files, create backups, move folders, or mutate Codex state.

Apply mode is backup-first and archive-only. It does not permanently delete chats, logs, worktrees, memories, skills, plugins, automations, or credentials.

The daemon is narrower than full maintenance. It only watches Codex log files, waits for Codex to exit, rotates logs above the configured threshold, writes JSONL status, and continues running.

## Requirements

- Python 3.11 or newer.
- Windows, macOS, or Linux for report/manual mode.
- Windows for `scripts\codex-state-maintainerd.cmd` daemon helpers.
- A local Codex home directory, usually:
  - Windows: `%USERPROFILE%\.codex`
  - macOS/Linux: `~/.codex`

No third-party Python dependencies are required.

## Quick Start

Run a read-only report:

```bash
python scripts/codex_state_maintainer.py
```

Show raw thread IDs, titles, and paths only when needed:

```bash
python scripts/codex_state_maintainer.py --details
```

Use a non-default Codex home:

```bash
python scripts/codex_state_maintainer.py --codex-home /path/to/.codex
```

On Windows PowerShell:

```powershell
python .\scripts\codex_state_maintainer.py
```

## Full Maintenance

Create backups only:

```bash
python scripts/codex_state_maintainer.py --backup-only
```

Apply full maintenance after you have created handoffs for active work you may want to resume:

```bash
python scripts/codex_state_maintainer.py --apply --archive-older-than-days 10 --worktree-older-than-days 7
```

If Codex is running, full apply mode will skip mutations unless you explicitly ask it to wait:

```bash
python scripts/codex_state_maintainer.py --apply --wait-for-codex-exit
```

Backup folders can contain private local Codex metadata. Keep them local unless you have reviewed their contents.

## Logs-Only Cleanup

Manual logs-only cleanup:

```bash
python scripts/codex_state_maintainer.py --apply --logs-only --wait-for-codex-exit
```

This mode only rotates Codex log files. It does not archive sessions, move worktrees, prune config, or normalize SQLite paths.

## Windows Daemon

Start the resident logs-only daemon:

```cmd
scripts\codex-state-maintainerd.cmd start
```

Check status:

```cmd
scripts\codex-state-maintainerd.cmd status
```

Stop it:

```cmd
scripts\codex-state-maintainerd.cmd stop
```

Run in the foreground for debugging:

```cmd
scripts\codex-state-maintainerd.cmd foreground
```

The daemon writes JSONL status to:

```text
%USERPROFILE%\.codex\maintenance-runs\codex-state-maintainerd.log.jsonl
```

Typical events include:

- `started`
- `check`
- `waiting_for_codex_exit`
- `rotated`
- `rotation_error`
- `stopped`

## Handoffs First

Before archiving old active chats, create handoff documents for any repo/session you may want to continue.

A useful handoff captures:

- repo/path and branch
- current goal
- completed work
- files touched or investigated
- commands/tests already run
- known errors or warnings
- open decisions
- constraints and do-not-touch areas
- next concrete steps

See [references/handoff-template.md](references/handoff-template.md) for a starter template.

## Output Privacy

Without `--details`, reports avoid printing raw thread IDs, chat titles, local paths, and process paths where practical. Counts and pseudonymous labels are used instead.

Use `--details` only when you need diagnostic precision and are comfortable seeing local identifiers in terminal output.

## Development

Run the smoke tests:

```bash
python tests/smoke_test.py
```

Or with pytest:

```bash
python -m pytest
```

Run syntax checks:

```bash
python -m py_compile scripts/codex_state_maintainer.py tests/smoke_test.py
```

## Repository Layout

```text
scripts/
  codex_state_maintainer.py       Main CLI and daemon logic
  codex-state-maintainerd.cmd     Windows daemon command shim
  codex-state-maintainerd.ps1     Windows daemon launcher
tests/
  smoke_test.py            Fake Codex-home smoke tests
references/
  handoff-template.md      Handoff template for active work
agents/
  openai.yaml              Optional Codex-facing metadata
assets/
  *.png, *.svg             README assets
```

## License

MIT. See [LICENSE](LICENSE).

## Status

This project is a local maintenance utility. Review output before applying changes, and keep backups private unless you have inspected them.

## Flow

![Codex State Maintainer flow](assets/codex-state-maintainer-flow.svg)

## Acknowledgements

This project was built after studying the safety-first maintenance ideas in the `vibeforge1111/keep-codex-fast` Codex skill. This repository is a separate open source utility with its own name, CLI, daemon launcher, tests, and release documentation.
