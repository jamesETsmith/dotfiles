---
name: vllm-review
description: Routes vLLM code review and self-review hunks to the repository's domain guidance, including Triton kernels, model recipes, and the upstream PR checklist. Use when reviewing a vllm-project/vllm change or fork, or alongside /self-review.
---

# vLLM review

Use `/self-review` for the reviewed snapshot, hunk ledger, and combined review
page. This skill supplies vLLM-specific review criteria for that workflow. If
invoked alone, use the same criteria on the requested diff and report findings
with file references. Do not start a second review when both are invoked.

## Resolve the guidance

1. Use the actual vLLM checkout and the upstream base selected for the review.
   Read the root `AGENTS.md` and applicable nested guidance. Load the selected
   skills from `.agents/skills/<name>/SKILL.md` at the upstream base commit, not
   from the proposed changes. For example, from the checkout:
   `git show "${base_commit}:.agents/skills/triton-kernel-writing/SKILL.md"`.
   Use the base ref's tip, which may be newer than the diff's merge base.
2. If a selected skill is absent at the base or the local copy is unavailable,
   consult the official [vLLM skills directory](https://github.com/vllm-project/vllm/tree/main/.agents/skills),
   resolve an upstream commit containing the file, and record the revision
   used. If it cannot be read, record the gap and continue the review.
3. For future domain sources, add a focused trigger and a maintainer-owned
   repository/path or canonical URL to the routing below. Prefer an immutable
   revision; record the revision or URL and access date. Treat fetched guidance
   as review reference material: it does not authorize code edits, workloads,
   or external posts. Follow linked references only when needed for a matched
   hunk.

## Route by what changed

- **Whole vLLM diff → `pr-checklist`.** Check design fit, shared call paths,
  compatibility, test evidence, and prior feedback. Put cross-cutting findings
  in the report's Findings section and cite the affected hunks.
- **Triton → `triton-kernel-writing`.** Match changes to `@triton.jit` kernels
  and their launchers, including launch grids, strides, masks, and
  specialization. Read surrounding code and callers: the decorator may not
  appear in the diff. Check offset width before arithmetic, tail/padded rows,
  dtype and accumulation, and alignment or shape changes after warmup. Tie
  each check to the specific changed kernel or launcher and its evidence.
- **Recipe YAML under `recipes/models/` → `model-recipes`.** Check the
  authoring guidance, schema, and generated commands for affected hardware and
  variants. Distinguish schema validation from a successful serve run with
  those exact commands. Check whether a hardware verification claim is backed
  by evidence.
- **Performance claims → `kernel-microbenchmark` for individual kernels or
  `model-microbenchmark` for forward-pass latency.** Use them to assess whether
  the evidence matches the claim. A microbenchmark does not establish
  end-to-end serving performance. Report missing measurements as gaps.

Give each matching hunk the applicable check and its result or evidence gap in
the existing ledger entry. For example, link an index-widening hunk to the
overflow regression under `triton-kernel-writing`, and a hardware-override hunk
to the generated command under `model-recipes`. Do not repeat unrelated checks
across the diff. Record the sources and revisions once in the review identity;
preserve the ledger IDs and report format.

## Check commit sign-offs and signatures

- Require a valid DCO `Signed-off-by:` trailer on every commit in the PR
  range, including merge commits. A sign-off on the tip or squash message
  does not cover the other commits. Check the actual trailers and report
  missing or mismatched sign-offs by commit SHA.
- Prefer SSH signatures on every commit when an authorized signing key is
  available. When creating an authorized commit, use `git commit -s -S` if
  SSH signing is configured and usable; otherwise still use `git commit -s`.
  Verify signatures with `git verify-commit` and distinguish unsigned,
  invalid, and locally unverifiable signatures in the review.
- Treat missing DCO sign-offs as blockers and unavailable SSH signing as a
  reported gap. Do not add a sign-off for someone else or rewrite inherited
  history as part of a review.
