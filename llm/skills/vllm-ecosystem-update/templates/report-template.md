# vLLM Ecosystem Update: YYYY-MM-DD

**Window (UTC):** YYYY-MM-DDTHH:MM:SSZ to YYYY-MM-DDTHH:MM:SSZ | **Repositories:** ok/3 checked | **Detailed PRs:** n

## vLLM

### Perf updates

#### Cross-model

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Scope:** Broad | **Models:** <models or model-independent> | **Hardware:** <GPU(s) or not stated>
- **Change:** <what changed and why it matters across models>
- **Performance:** <numbers with conditions, or No benchmark reported>
- **Mechanism:** <kernel/runtime/system mechanism>
- **Caveats:** <limits, missing evidence, rollout or compatibility risk>

#### <Model family>

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Scope:** Single model: <name> | **Models:** <name> | **Hardware:** <GPU(s) or not stated>
- **Change:** <what changed for this model>
- **Performance:** <numbers with conditions, or No benchmark reported>
- **Mechanism:** <kernel/runtime/system mechanism>
- **Caveats:** <limits, missing evidence, rollout or compatibility risk>

### Model Updates

#### <Model family>

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **AMD validation:** <implemented/validated/not established> | **Backend/kernels:** <backend and kernels>
- **Change:** <architecture added or made runnable on AMD, and why it matters>
- **Performance:** <numbers with conditions, or No benchmark reported>
- **Unsupported:** <what remains missing or untested>

### vLLM Core Changes and RFCs

#### Cross-model

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Scope:** Broad | **Models:** <models or model-independent>
- **Change:** <engine, runtime, platform, correctness, or RFC change>
- **Performance:** <numbers with conditions, or No benchmark reported>
- **Mechanism:** <kernel/runtime/system mechanism>
- **Caveats:** <limits, compatibility risk, rollout status>

## aiter

### Perf updates

#### Cross-model

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Impact:** <Broad/Operator-specific> | **Mechanism:** <Tuning/Kernel rewrite: FlyDSL/etc.> | **Downstream:** <vLLM/API/build impact>
- **Change:** <implementation and old path>
- **Performance:** <numbers and conditions, or No benchmark reported>
- **Coverage:** <shapes, dtypes, GPU architectures, fallback>
- **Risk:** <compatibility, rollout, missing validation>

### Core aiter changes and RFCs

#### Cross-model

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Impact:** <Broad/Operator-specific> | **Downstream:** <vLLM/API/build impact>
- **Change:** <API, dispatch, default backend, packaging, build, or RFC change>
- **Performance:** <numbers and conditions, or No benchmark reported>
- **Coverage:** <shapes, dtypes, GPU architectures, fallback>
- **Risk:** <compatibility, rollout, missing validation>

## atom

### Perf updates

#### Cross-model

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Type:** <Performance> | **vLLM status:** <propagation status + link when applicable>
- **Change:** <what is new in ATOM>
- **Performance:** <numbers and conditions, or No benchmark reported>
- **Propagation evidence:** <lineage/equivalence evidence, or searches performed>
- **Downstream potential:** <what could move to AITER/vLLM and blockers>

### New model Impl

#### <Model family>

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Type:** New model implementation | **vLLM status:** <propagation status + link when applicable>
- **Change:** <architecture added and how ATOM executes it>
- **Performance:** <numbers and conditions, or No benchmark reported>
- **Propagation evidence:** <lineage/equivalence evidence, or searches performed>
- **Downstream potential:** <what could move to AITER/vLLM and blockers>

### Core ATOM changes and RFC

#### Cross-model

##### [#<number> — <title>](<url>) — <Open/Draft/Merged/Closed>
**Activity:** <what changed in this window> | **Type:** <Runtime/Operator/Parallelism/etc.> | **vLLM status:** <propagation status + link when applicable>
- **Change:** <runtime, operator, memory, quantization, or RFC change>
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
