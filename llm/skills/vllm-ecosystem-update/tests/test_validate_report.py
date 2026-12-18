#!/usr/bin/env python3
"""Unit tests for the vLLM ecosystem update report validator."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_report.py"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_report", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validate = load_module().validate

VALID = """# vLLM Ecosystem Update: 2026-12-04

**Window (UTC):** start to end | **Repositories:** 3/3 checked | **Detailed PRs:** 2

## vLLM

### Perf updates

#### Cross-model

##### [#1 — Title](https://example.com/1) — Open
- **Change:** something
- **Performance:** No benchmark reported

### Model Updates

#### Ripple

##### [#2 — Title](https://example.com/2) — Merged
- **Change:** something

### vLLM Core Changes and RFCs

#### Cross-model

None in this window.

## aiter

### Perf updates

#### Cross-model

None in this window.

### Core aiter changes and RFCs

#### Cross-model

None in this window.

## atom

### Perf updates

#### Cross-model

None in this window.

### New model Impl

#### Cross-model

None in this window.

### Core ATOM changes and RFC

#### Cross-model

None in this window.

## Watchlist

| Repo | PR | Model/area | Why watch | Status |
|---|---|---|---|---|
| vllm-project/vllm | [#3](https://example.com/3) | area | reason | Open |

## Repository status

| Repository | Status | Active candidates | Included | Notes |
|---|---|---:|---:|---|
| vllm-project/vllm | ok | 1 | 1 | |
"""


def test_valid_report_passes():
    assert validate(VALID) == []


def test_missing_repository_section_fails():
    assert validate(VALID.replace("## atom", "## atomo")) != []


def test_reordered_sections_fail():
    assert validate(VALID.replace("## vLLM", "## vllm")) != []


def test_extra_h3_in_repository_section_fails():
    broken = VALID.replace("### Perf updates\n\n#### Cross-model", "### Perf updates\n\n### Extra section\n\n#### Cross-model", 1)
    assert validate(broken) != []


def test_extra_h2_between_repositories_fails():
    broken = VALID.replace("## aiter", "## Watchlist\n\n## aiter", 1)
    assert validate(broken) != []


def test_empty_section_fails():
    broken = VALID.replace("None in this window.\n\n### Core aiter", "### Core aiter", 1)
    assert validate(broken) != []


def test_code_fence_headings_are_ignored():
    report = VALID.replace(
        "## vLLM",
        "```\n## not a heading\n```\n\n## vLLM",
        1,
    )
    assert validate(report) == []


def test_bad_title_fails():
    assert validate(VALID.replace("# vLLM Ecosystem Update: 2026-12-04", "# Other Report")) != []


def test_multiple_h1_titles_fail():
    broken = VALID.replace("**Window (UTC):**", "# Second Title\n\n**Window (UTC):**", 1)
    assert validate(broken) != []
