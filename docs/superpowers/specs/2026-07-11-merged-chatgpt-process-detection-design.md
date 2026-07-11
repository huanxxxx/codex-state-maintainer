# Merged ChatGPT Process Detection Design

## Objective

Keep log rotation blocked while the merged Codex desktop application is active, even though its Windows host executable is now named `ChatGPT.exe`.

## Detection Boundary

- Preserve the existing `Codex.exe` and `codex.exe app-server` matches.
- Treat `ChatGPT.exe` as Codex only when its command line identifies the Codex product through either the `OpenAI.Codex_` packaged-app path or the Codex application data directory.
- Do not treat an arbitrary `ChatGPT.exe` process as Codex.
- Preserve pseudonymous reporting: return PID and process name, not raw command lines.

## Implementation

Extract the Windows row predicate into a small pure helper so representative process rows can be tested without starting or stopping desktop applications. `codex_processes_running()` will use that helper while retaining its existing failure behavior.

## Tests

Add unit coverage for the current merged-app main process, a Codex-data child process, a generic ChatGPT process, and the existing `codex.exe app-server` behavior. Run the full suite after the focused red-green cycle.
