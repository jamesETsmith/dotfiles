---
name: vllm-ecosystem-update
description: Produce a daily AMD-focused update from vllm-project/vllm, ROCm/aiter, and ROCm/ATOM pull requests and default-branch commits. Tracks ROCm performance work, new AMD model support, broad versus model-specific impact, AITER kernel implementation and tuning methods, and whether ATOM work has reached vLLM. Use when the user asks for a daily vLLM ecosystem update, recent AMD or ROCm vLLM changes, AITER performance changes, ATOM model work, or cross-repo status across vLLM, AITER, and ATOM.
---

# vLLM Ecosystem Update

Create an evidence-based daily report of important AMD inference work across:

- [vllm-project/vllm](https://github.com/vllm-project/vllm)
- [ROCm/aiter](https://github.com/ROCm/aiter)
- [ROCm/ATOM](https://github.com/ROCm/ATOM)

Prioritize performance, model enablement, reusable kernels, runtime architecture, and changes likely
to propagate between repositories. Do not turn the report into a list of every PR.

## Window and state

Use the window requested by the user. Otherwise, read
`~/.local/state/vllm-ecosystem-update/state.json` and start at its `last_successful_until`. On the
first run, use the preceding 24 hours. Use the current UTC time as the exclusive end. State is:

```json
{"last_successful_until":"2026-12-01T15:00:00Z"}
```

Only advance state after all three repositories were checked and the report was saved. If a
repository fails, report the failure and leave state unchanged so the next run does not create a
gap. Save reports to
`${VLLM_ECOSYSTEM_UPDATE_DIR:-$HOME/vllm-ecosystem-updates}/YYYY-MM-DD.md`. If that filename exists
for a different window, append `-HHMMSSZ`.

## Collect candidates

The skill requires GitHub access. Prefer an authenticated `gh` CLI session; `GH_TOKEN` and
`GITHUB_TOKEN` also work. Do not ask for a token unless public API rate limits actually block the
run.

```bash
SKILL=~/.agents/skills/vllm-ecosystem-update
python3 "$SKILL/scripts/fetch_prs.py" \
  --since '<UTC start>' --until '<UTC end>' \
  --output /tmp/vllm-ecosystem-prs.json
```

The script collects PRs whose `updated_at` falls inside the window plus commits that reached each
repository's default branch during the window. It retrieves full PR metadata and changed-file
names for every AITER and ATOM candidate. Because vLLM has much higher PR volume,
it first filters vLLM search results for explicit AMD, ROCm, AITER, AMD GPU architecture, HIP,
Composable Kernel, FlyDSL, or Triton-AMD signals in the title, body, or labels, then enriches those
matches. This intentionally catches newly opened, pushed, reviewed, closed, and merged PRs without
spending API quota on clearly unrelated vLLM work. Report both `candidate_count` and
`enriched_count`; do not imply that every vLLM PR was read in full. Treat a timestamp-only update
as a candidate, not proof that substantive work happened.

Review `default_branch_commits` to catch direct pushes and to verify what actually shipped. For a
relevant commit, query `GET /repos/<owner>/<repo>/commits/<sha>/pulls` with `gh api` to associate it
with a PR. Deduplicate merge/squash commits against the PR card. If no PR is associated, inspect
the commit diff and report it using `<short SHA> — <commit subject>` in place of a PR number. This
default-branch pass is required for AITER and ATOM; for vLLM it is primarily a merge-status check.

For every PR or direct commit that may enter the report, inspect the full discussion and diff. Use
`gh pr view <number> --repo <owner/repo> --comments` and
`gh pr diff <number> --repo <owner/repo>`. Inspect commit history or checks when needed. Never
classify implementation language, model scope, performance mechanism, or downstream status from
the title alone.

Record the activity that occurred in the window: **opened**, **new commits**, **material review or
benchmark update**, **merged**, **closed**, or **reopened**. Exclude PRs that only received bot
noise, formatting, merge-base churn, or an unrelated comment during the window.

## Evidence rules

- Link every reported claim to its PR. Add links to benchmarks, source PRs, or downstream PRs when
  those are the evidence for an important claim.
- Quote performance numbers only when the PR, linked benchmark artifact, or code review states the
  workload and comparison. Include hardware, model, precision, TP/EP, batch or concurrency,
  ISL/OSL, and baseline when available.
- Distinguish a measured speedup from an expected speedup. Write `No benchmark reported` rather
  than inferring performance from an optimization-shaped diff.
- Do not equate microbenchmark improvement with end-to-end serving improvement.
- State whether a PR is open, draft, merged, or closed. Work in an open PR is not shipped.
- Treat filenames and imports as supporting evidence, not conclusive evidence. Read the changed
  implementation before assigning a kernel technology.
- Prefer `Not established` over a speculative cross-repo match.

## vLLM triage

Include a vLLM PR when it has material ROCm/AMD relevance. Signals include ROCm labels, AMD GPU
guards, AITER or Composable Kernel integration, ROCm CI, AMD benchmark results, AMD-specific
configuration, or a generic engine/kernel change explicitly tested or motivated on AMD. Do not
include a generic PR merely because it could theoretically run on AMD.

Assign exactly one primary category:

1. **Broad performance and architecture** — affects the engine, scheduler, memory/KV-cache,
   parallelism, quantization path, attention backend, compilation, communication, or reusable
   operators across multiple model families.
2. **Model-specific performance** — optimizes one named model or tightly related family without a
   demonstrated reusable path.
3. **New model support on AMD** — a `[Model]`/model enablement PR that adds a model architecture or
   makes an existing vLLM model runnable on AMD. A model config tweak is not automatically a new
   model implementation.
4. **Platform, correctness, and CI** — meaningful ROCm enablement, compatibility, reliability, or
   test coverage without a primary performance contribution.

Set **Scope** to:

- `Broad` when the changed path is reusable and evidence identifies multiple models/families or a
  model-independent subsystem.
- `Single model: <name>` when the change is gated to one model/family or evidence covers only a
  specialized implementation.
- `Unclear` when the diff suggests reuse but the PR does not establish consumers. Do not promote a
  change to Broad based only on where the helper is located.

Within each category, group by normalized model family and sort model names alphabetically. Put
model-independent entries under `Cross-model` first. If one PR affects several named models, list
it once under `Cross-model` and enumerate them in **Models**.

For `[Model]` PRs, explicitly answer: what architecture was added, whether AMD/ROCm execution is
implemented or validated, which kernels/backends it uses, and what remains unsupported. Exclude
model PRs with no established AMD relevance.

## AITER triage

Report performance work and changes with broad downstream consequences: public API or dispatch
changes, default backend changes, packaging/build compatibility, operator replacement, reusable
kernel additions, new datatype/quantization support, and changes affecting vLLM integration.
Routine fixes and narrow tests go in Notable maintenance only if downstream users must act.

Classify the performance mechanism as one or more of:

- `Tuning` — tile/block/wave parameters, heuristics, generated configs, architecture-specific
  selection, or expanded tuning coverage with the same kernel design.
- `Kernel rewrite` — materially new kernel algorithm or implementation. Name the technology:
  `FlyDSL`, `Gluon`, `assembly`, `HIP/C++`, `Triton`, `Composable Kernel`, or `other`.
- `Fusion`, `memory/layout`, `dispatch/selection`, `communication`, `quantization`, or
  `build/runtime` when that is more accurate.

When several layers are involved, separate the kernel implementation from its Python/C++ binding
and dispatch layer. A Python file is not evidence that a kernel is written in FlyDSL or Gluon.
For rewrites, explain what old path is replaced, fallback behavior, supported shapes/dtypes/GPU
architectures, and whether vLLM consumes the affected API. Mark potentially breaking changes.

## ATOM triage and propagation check

ATOM is an inference sandbox and early signal. Report new model implementations and changes with
plausible broad downstream impact: new reusable operators, execution/runtime designs, attention
or MoE paths, quantization, parallelism, memory management, and substantial measured performance
work.

For each reported ATOM item, search current vLLM PRs and code, not just the daily window. Search by
model architecture/config names, operator names, distinctive symbols, linked issue/PR numbers,
and implementation approach. If AITER is involved, search it too. Assign one propagation status:

- `In vLLM` — equivalent code is merged; link the commit or PR and note important differences.
- `vLLM PR open` — a matching port/integration is open; link it.
- `Analogous only` — vLLM has a similar capability, but lineage or equivalence is not established.
- `Not found in vLLM` — searches found no implementation or PR; list the search terms used.
- `Not applicable` — sandbox-only experiment with no sensible vLLM destination.

Do not claim that ATOM work “landed” based on similar names or behavior. Establish lineage through
links, authorship/comments, distinctive code, or an explicit port. Also call out the reverse case
when ATOM is evaluating work already present in vLLM.

## Ranking

Rank items within their required model grouping by:

1. merged broad changes with measured end-to-end gains;
2. open broad changes likely to affect many AMD workloads;
3. new AMD model enablement;
4. measured single-model performance work;
5. unbenchmarked or narrower maintenance.

Use at most 15 detailed items by default. Put additional relevant PRs in a compact Watchlist. Do
not fill the quota when little happened.

## Output format

Keep these sections and their order. Write `None in this window.` for an empty section.

```markdown
# vLLM Ecosystem Update: <YYYY-MM-DD>

**Window (UTC):** <start> to <end> | **Repositories:** <ok>/3 checked | **Detailed PRs:** <n>

## TL;DR

- <3-6 bullets ordered by downstream impact; include status and strongest measured result>

## vLLM: Broad performance and architecture

### Cross-model

#### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Scope:** Broad | **Models:** <models or model-independent> | **Hardware:** <GPU(s) or not stated>
- **Change:** <what changed and why it matters across models>
- **Performance:** <numbers with conditions, or No benchmark reported>
- **Mechanism:** <kernel/runtime/system mechanism>
- **Caveats:** <limits, missing evidence, rollout or compatibility risk>

### <Model family>
<same card shape; model headings alphabetized>

## vLLM: Model-specific performance

### <Model family>
<same card shape, with Scope: Single model: <name>>

## vLLM: New model support on AMD

### <Model family>
<card stating architecture, AMD validation, backend/kernels, performance, and unsupported pieces>

## vLLM: Platform, correctness, and CI

### Cross-model
<same card shape>

## AITER: High-impact and performance changes

### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <activity> | **Impact:** <Broad/Operator-specific> | **Mechanism:** <Tuning/Kernel rewrite: FlyDSL/etc.> | **Downstream:** <vLLM/API/build impact>
- **Change:** <implementation and old path>
- **Performance:** <numbers and conditions, or No benchmark reported>
- **Coverage:** <shapes, dtypes, GPU architectures, fallback>
- **Risk:** <compatibility, rollout, missing validation>

## ATOM: Models and upstream signals

### <Model family or Cross-model>

#### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <activity> | **Type:** <New model/Performance/Runtime/etc.> | **vLLM status:** <propagation status + link when applicable>
- **Change:** <what is new in ATOM>
- **Performance:** <numbers and conditions, or No benchmark reported>
- **Propagation evidence:** <lineage/equivalence evidence, or searches performed>
- **Downstream potential:** <what could move to AITER/vLLM and blockers>

## Watchlist

| Repo | PR | Model/area | Why watch | Status |
|---|---|---|---|---|
| <repo> | [#n](url) | <model/area> | <one sentence> | <status> |

## Repository status

| Repository | Status | Active candidates | Included | Notes |
|---|---|---:|---:|---|
| vllm-project/vllm | <ok/error> | <n> | <n> | <n enriched for AMD/ROCm signals; n default-branch commits; rate limit or coverage note> |
| ROCm/aiter | <ok/error> | <n> | <n> | |
| ROCm/ATOM | <ok/error> | <n> | <n> | |
```

## Final checks

Before saving, verify:

- every vLLM item has one category, one scope, and the correct alphabetical model grouping;
- every performance number has a baseline and workload context, or its missing context is noted;
- every AITER rewrite names the implementation technology based on the diff;
- every ATOM item has a propagation status and evidence;
- open work is not described as shipped;
- source failures and API truncation/rate limits are visible;
- the report contains no PR whose only activity was noise.
