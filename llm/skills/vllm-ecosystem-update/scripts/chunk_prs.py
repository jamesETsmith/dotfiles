#!/usr/bin/env python3
"""Split fetched PR candidates into per-repository chunks for parallel subagent analysis."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_CHUNK_SIZE = 8


def chunk_payload(payload: dict, chunk_size: int) -> dict:
    if chunk_size < 1:
        raise ValueError("chunk size must be at least 1")

    index: dict = {
        "since": payload.get("since"),
        "until": payload.get("until"),
        "chunk_size": chunk_size,
        "authenticated": payload.get("authenticated"),
        "repositories": [],
        "chunks": [],
    }
    for repo in payload.get("repositories", []):
        name = repo.get("repo") or "unknown"
        pulls = repo.get("pulls") or []
        repo_entry = {
            "repo": name,
            "status": repo.get("status"),
            "candidate_count": repo.get("candidate_count"),
            "enriched_count": repo.get("enriched_count"),
            "chunks": [],
        }
        for number, start in enumerate(range(0, len(pulls), chunk_size), start=1):
            part = pulls[start : start + chunk_size]
            repo_entry["chunks"].append(
                {
                    "chunk": number,
                    "start": start + 1,
                    "end": min(start + chunk_size, len(pulls)),
                    "count": len(part),
                }
            )
        index["repositories"].append(repo_entry)
        index["chunks"].extend(
            {"repo": name, **entry} for entry in repo_entry["chunks"]
        )
    return index


def write_chunks(payload: dict, output_dir: Path, chunk_size: int) -> tuple[list[Path], dict]:
    index = chunk_payload(payload, chunk_size)
    output_dir.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for repo in payload.get("repositories", []):
        name = repo.get("repo") or "unknown"
        pulls = repo.get("pulls") or []
        slug = name.replace("/", "__")
        for number, start in enumerate(range(0, len(pulls), chunk_size), start=1):
            part = pulls[start : start + chunk_size]
            path = output_dir / f"{number:02d}-{slug}.json"
            path.write_text(
                json.dumps(
                    {
                        "repo": name,
                        "url": repo.get("url"),
                        "since": payload.get("since"),
                        "until": payload.get("until"),
                        "status": repo.get("status"),
                        "candidate_count": repo.get("candidate_count"),
                        "enriched_count": repo.get("enriched_count"),
                        "pulls": part,
                    },
                    indent=2,
                )
                + "\n"
            )
            written.append(path)

    (output_dir / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    return written, index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="fetched candidates JSON from fetch_prs.py")
    parser.add_argument("--output-dir", required=True, help="directory for chunk files and index.json")
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        help=f"candidates per subagent task (default: {DEFAULT_CHUNK_SIZE})",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="print the dispatch summary as text or JSON",
    )
    args = parser.parse_args()

    try:
        payload = json.loads(Path(args.input).read_text())
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read candidates from {args.input}: {error}", file=sys.stderr)
        return 1

    try:
        written, index = write_chunks(payload, Path(args.output_dir), args.chunk_size)
    except ValueError as error:
        print(f"Invalid chunk size: {error}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(index, indent=2))
        return 0

    for repo in index["repositories"]:
        if not repo["chunks"]:
            print(f"{repo['repo']}: no candidates")
            continue
        for entry in repo["chunks"]:
            print(
                f"{repo['repo']}: chunk {entry['chunk']} "
                f"(PRs {entry['start']}-{entry['end']}, {entry['count']})"
            )
    print(f"chunk files: {len(written)}")
    print(f"index: {Path(args.output_dir) / 'index.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
