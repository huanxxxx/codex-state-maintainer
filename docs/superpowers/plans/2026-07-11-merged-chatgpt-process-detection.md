# Merged ChatGPT Process Detection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Detect the merged Codex desktop host without misclassifying unrelated ChatGPT processes.

**Architecture:** Add a pure Windows process-row predicate and route existing CIM rows through it. Test representative names and command lines directly, leaving daemon behavior and process enumeration unchanged.

**Tech Stack:** Python 3.11+, pytest, Windows CIM process metadata.

## Global Constraints

- Preserve existing Codex process matches.
- Match `ChatGPT.exe` only with Codex product identity.
- Do not expose raw command lines in returned process labels.
- Do not change daemon log scope or rotation behavior.

---

### Task 1: Merged Desktop Process Recognition

**Files:**
- Modify: `scripts/codex_state_maintainer.py`
- Create: `tests/test_process_detection.py`

**Interfaces:**
- Consumes: Windows process `name` and `command_line` strings.
- Produces: `is_codex_windows_process(name: str, command_line: str) -> bool`.

- [ ] **Step 1: Write failing parameterized tests** covering packaged `ChatGPT.exe`, Codex-data `ChatGPT.exe`, generic `ChatGPT.exe`, legacy `Codex.exe`, and `codex.exe app-server`.
- [ ] **Step 2: Run `python -m pytest tests/test_process_detection.py -q`** and confirm failure because the helper is absent.
- [ ] **Step 3: Implement the minimal pure predicate** and replace the inline Windows condition with it.
- [ ] **Step 4: Run focused and complete verification:** `python -m pytest tests/test_process_detection.py -q`, `python -m pytest -q`, and `python -m py_compile scripts/codex_state_maintainer.py tests/test_process_detection.py`.
- [ ] **Step 5: Commit** the implementation, tests, design, and plan with message `fix: detect merged Codex desktop host`.
