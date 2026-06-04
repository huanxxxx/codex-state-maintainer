# Keep Codex Fast

Safe, backup-first maintenance for local Codex state.

Keep Codex Fast helps heavy Codex users inspect and clean local state without losing continuity. It is intentionally conservative: report mode is read-only, apply mode archives instead of deleting, and the resident daemon is logs-only.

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
- Windows for `scripts\keep-codex-fastd.cmd` daemon helpers.
- A local Codex home directory, usually:
  - Windows: `%USERPROFILE%\.codex`
  - macOS/Linux: `~/.codex`

No third-party Python dependencies are required.

## Quick Start

Run a read-only report:

```bash
python scripts/keep_codex_fast.py
```

Show raw thread IDs, titles, and paths only when needed:

```bash
python scripts/keep_codex_fast.py --details
```

Use a non-default Codex home:

```bash
python scripts/keep_codex_fast.py --codex-home /path/to/.codex
```

On Windows PowerShell:

```powershell
python .\scripts\keep_codex_fast.py
```

## Full Maintenance

Create backups only:

```bash
python scripts/keep_codex_fast.py --backup-only
```

Apply full maintenance after you have created handoffs for active work you may want to resume:

```bash
python scripts/keep_codex_fast.py --apply --archive-older-than-days 10 --worktree-older-than-days 7
```

If Codex is running, full apply mode will skip mutations unless you explicitly ask it to wait:

```bash
python scripts/keep_codex_fast.py --apply --wait-for-codex-exit
```

Backup folders can contain private local Codex metadata. Keep them local unless you have reviewed their contents.

## Logs-Only Cleanup

Manual logs-only cleanup:

```bash
python scripts/keep_codex_fast.py --apply --logs-only --wait-for-codex-exit
```

This mode only rotates Codex log files. It does not archive sessions, move worktrees, prune config, or normalize SQLite paths.

## Windows Daemon

Start the resident logs-only daemon:

```cmd
scripts\keep-codex-fastd.cmd start
```

Check status:

```cmd
scripts\keep-codex-fastd.cmd status
```

Stop it:

```cmd
scripts\keep-codex-fastd.cmd stop
```

Run in the foreground for debugging:

```cmd
scripts\keep-codex-fastd.cmd foreground
```

The daemon writes JSONL status to:

```text
%USERPROFILE%\.codex\maintenance-runs\keep-codex-fastd.log.jsonl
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
python -m py_compile scripts/keep_codex_fast.py tests/smoke_test.py
```

## Repository Layout

```text
scripts/
  keep_codex_fast.py       Main CLI and daemon logic
  keep-codex-fastd.cmd     Windows daemon command shim
  keep-codex-fastd.ps1     Windows daemon launcher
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
