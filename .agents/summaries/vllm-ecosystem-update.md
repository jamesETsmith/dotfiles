# vLLM ecosystem update skill

Added `llm/skills/vllm-ecosystem-update`, a daily AMD-focused digest skill for:

- `vllm-project/vllm`
- `ROCm/aiter`
- `ROCm/ATOM`

The skill classifies broad versus model-specific vLLM work, tracks new model support on AMD,
identifies AITER tuning and kernel rewrite technologies from diffs, and checks whether ATOM work
has propagated to vLLM. Its stdlib-only collector uses authenticated GitHub access when available,
records recently active PR metadata and changed files, and includes default-branch commits to catch
direct pushes and verify shipped work.

Validation:

- Live GitHub smoke test succeeded for all three repositories.
- Python compilation and JSON parsing passed.
- Relevant pre-commit hooks passed with `yamlfmt` skipped.
- Full pre-commit is blocked before running hooks because the repository-pinned `yamlfmt` requires
  Go's `slices` package, which is unavailable in the installed Go toolchain/GOROOT.
