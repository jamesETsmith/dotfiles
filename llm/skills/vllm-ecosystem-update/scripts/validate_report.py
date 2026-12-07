#!/usr/bin/env python3
"""Validate a vLLM ecosystem update report against the required structure.

The report must contain the three repository sections in order, each with its required
subsection headings. Auxiliary sections (for example TL;DR or Watchlist) are allowed before
the first repository section or after the last one, but nothing may be interleaved inside the
core sequence. Headings inside fenced code blocks are ignored.

Stdlib only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

TITLE_RE = re.compile(r"^vLLM Ecosystem Update: \d{4}-\d{2}-\d{2}$")
HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*$")

REPO_SECTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "vLLM",
        ("Perf updates", "Model Updates", "vLLM Core Changes and RFCs"),
    ),
    (
        "aiter",
        ("Perf updates", "Core aiter changes and RFCs"),
    ),
    (
        "atom",
        ("Perf updates", "New model Impl", "Core ATOM changes and RFC"),
    ),
)


def parse_headings(text: str) -> list[tuple[int, int, str]]:
    headings: list[tuple[int, int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append((number, len(match.group(1)), match.group(2)))
    return headings


def section_has_content(lines: list[str], start: int, end: int) -> bool:
    for line in lines[start:end]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        return True
    return False


def validate(text: str) -> list[str]:
    errors: list[str] = []
    lines = text.splitlines()
    headings = parse_headings(text)

    h1 = [item for item in headings if item[1] == 1]
    if len(h1) != 1:
        errors.append(f"Expected exactly one H1 title, found {len(h1)}.")
    elif not TITLE_RE.match(h1[0][2]):
        errors.append(
            f"Line {h1[0][0]}: title must match 'vLLM Ecosystem Update: YYYY-MM-DD', "
            f"found '{h1[0][2]}'."
        )

    by_text_level: dict[tuple[int, str], list[tuple[int, int, str]]] = {}
    for item in headings:
        by_text_level.setdefault((item[1], item[2]), []).append(item)

    core_start: int | None = None
    core_end: int | None = None
    for repo_name, subsections in REPO_SECTIONS:
        matches = by_text_level.get((2, repo_name), [])
        if len(matches) != 1:
            errors.append(
                f"Expected exactly one '## {repo_name}' section, found {len(matches)}."
            )
            continue
        repo_line = matches[0][0]
        if core_start is None:
            core_start = repo_line

        next_repo_line = len(lines) + 1
        for later_name, _ in REPO_SECTIONS:
            later = by_text_level.get((2, later_name), [])
            if later and later[0][0] > repo_line:
                next_repo_line = min(next_repo_line, later[0][0])

        inner = [
            item
            for item in headings
            if repo_line < item[0] < next_repo_line and item[1] == 3
        ]
        actual = [item[2] for item in inner]
        if actual != list(subsections):
            errors.append(
                f"Line {repo_line} (## {repo_name}): H3 subsections must be exactly "
                f"{list(subsections)}, found {actual}."
            )

        for subsection in subsections:
            found = [item for item in inner if item[2] == subsection]
            if not found:
                continue
            sub_line = found[0][0]
            core_end = sub_line
            following = [
                item
                for item in headings
                if sub_line < item[0] < next_repo_line and item[1] <= 3
            ]
            sub_end = following[0][0] - 1 if following else next_repo_line - 1
            if not section_has_content(lines, sub_line, sub_end):
                errors.append(
                    f"Line {sub_line} (### {subsection}): section has no content; write "
                    f"'None in this window.' when nothing qualifies."
                )

    if core_start is None:
        errors.append("No repository sections were found.")
    elif core_end is not None:
        core_headings = [item for item in headings if core_start <= item[0] <= core_end]
        allowed_h2 = {name for name, _ in REPO_SECTIONS}
        for line, level, text in core_headings:
            if level == 2 and text not in allowed_h2:
                errors.append(
                    f"Line {line}: unexpected H2 section '## {text}' inside the core report; "
                    f"move auxiliary sections outside the repository sections."
                )

    return errors


def default_report_path() -> Path:
    directory = Path(os.environ.get("VLLM_ECOSYSTEM_UPDATE_DIR", Path.home() / "vllm-ecosystem-updates"))
    return directory / f"{dt.date.today().isoformat()}.md"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "reports",
        nargs="*",
        help="Report files to validate (default: today's report in the output directory).",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Only print reports that failed validation.",
    )
    args = parser.parse_args()

    targets = [Path(report) for report in args.reports] or [default_report_path()]
    failed = 0
    for target in targets:
        try:
            text = target.read_text()
        except OSError as error:
            print(f"FAIL {target}: {error}", file=sys.stderr)
            failed += 1
            continue
        errors = validate(text)
        if errors:
            failed += 1
            print(f"FAIL {target}", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
        elif not args.quiet:
            print(f"OK   {target}")

    if failed:
        print(f"{failed} report(s) failed format validation.", file=sys.stderr)
        return 1
    if not args.quiet:
        print(f"All {len(targets)} report(s) match the required format.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
