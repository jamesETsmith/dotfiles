# vLLM ecosystem update report format guardrails

## Summary

Tightened `llm/skills/vllm-ecosystem-update` so every report follows one enforced skeleton:

- `## vLLM` with `### Perf updates`, `### Model Updates`, and `### vLLM Core Changes and RFCs`
- `## aiter` with `### Perf updates` and `### Core aiter changes and RFCs`
- `## atom` with `### Perf updates`, `### New model Impl`, and `### Core ATOM changes and RFC`

ATOM subsections were normalized to `###` for a consistent hierarchy. Auxiliary sections such as
TL;DR, Watchlist, and Repository status may appear before the repository sections or after them,
but not between them.

## Changes

- Updated `SKILL.md` output format, triage mapping, validation workflow, and final checks.
- Added `templates/report-template.md` with the exact heading skeleton.
- Added `scripts/validate_report.py`, a stdlib-only validator that enforces:
  - exactly one H1 matching `vLLM Ecosystem Update: YYYY-MM-DD`;
  - the three repository sections in order;
  - each repository's required H3 subsections, in order, with no extras;
  - content under every required subsection (`None in this window.` is acceptable);
  - no auxiliary H2 sections interleaved inside the core sequence;
  - headings inside fenced code blocks are ignored.
- Added `agents/repo-analyst.md`, a subagent brief that fixes the findings contract (activity,
  section, model grouping, ranking, performance evidence, ATOM propagation status).
- Added `scripts/chunk_prs.py` to split fetched candidates into per-repository chunks of about
  eight PRs, with an `index.json` mapping chunks to PR ranges.
- Added a `Parallel analysis with subagents` workflow to `SKILL.md`: one subagent per chunk, at
  most three concurrent, merge findings before drafting, then validate.
- Added `tests/test_chunk_prs.py` with four cases covering long-list splitting, chunk file
  contents, index persistence, empty repositories, and invalid chunk sizes.

## Tests

- `python3 -m pytest llm/skills/vllm-ecosystem-update/tests/ -q`: 13 passed.
- Validator accepted the template with a concrete date and rejected a deliberately broken copy
  with a non-zero exit and a specific error.
- Chunker ran against a live fetch: vLLM split into 2 chunks, AITER 1 chunk, ATOM 1 chunk.
- Pre-commit on the changed files with `yamlfmt` skipped: passed, including end-of-file fixing.

## Full output

- `/home/jamesmit/.cache/opencode/tmp/opencode/vllm-format-precommit.log`
