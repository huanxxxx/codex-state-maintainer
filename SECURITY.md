# Security Policy

## Supported Versions

The `main` branch is the supported development line.

## Reporting A Vulnerability

If you find a security or privacy issue, please report it privately to the repository maintainer instead of opening a public issue with sensitive details.

Include:

- affected command or mode
- operating system
- expected behavior
- observed behavior
- whether private local paths, thread IDs, chat titles, credentials, or logs were exposed

Do not include real Codex logs, session data, credentials, tokens, or backups unless the maintainer explicitly asks for a minimized reproduction.

## Sensitive Data Boundaries

Codex State Maintainer may inspect local Codex metadata and logs. It should not:

- collect telemetry
- make network calls
- read or copy credentials unless a user explicitly adds such behavior in their own fork
- print raw local identifiers in normal report mode
- mutate local state in report mode
- permanently delete user data

Backups and archived logs are private local artifacts.
