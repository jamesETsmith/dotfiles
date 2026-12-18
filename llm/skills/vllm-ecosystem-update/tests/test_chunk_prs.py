#!/usr/bin/env python3
"""Unit tests for the PR chunking script used by the vLLM ecosystem update skill."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "chunk_prs.py"


def load_module():
    spec = importlib.util.spec_from_file_location("chunk_prs", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


chunk_prs = load_module()


def make_payload() -> dict:
    def repo(name: str, count: int) -> dict:
        return {
            "repo": name,
            "status": "ok",
            "candidate_count": count,
            "enriched_count": count,
            "pulls": [
                {
                    "number": index,
                    "title": f"PR {index}",
                    "url": f"https://github.com/{name}/pull/{index}",
                    "state": "open",
                    "draft": False,
                    "author": "tester",
                    "created_at": "2026-12-01T00:00:00Z",
                    "updated_at": "2026-12-01T00:00:00Z",
                    "closed_at": None,
                    "merged_at": None,
                    "base": "main",
                    "head": "test",
                    "labels": [],
                    "body": "",
                    "commits": 1,
                    "additions": 1,
                    "deletions": 0,
                    "changed_files": 1,
                    "files": [],
                }
                for index in range(1, count + 1)
            ],
        }

    return {
        "since": "2026-12-01T00:00:00Z",
        "until": "2026-12-02T00:00:00Z",
        "authenticated": True,
        "repositories": [repo("vllm-project/vllm", 17), repo("ROCm/aiter", 3), repo("ROCm/ATOM", 0)],
    }


def test_chunk_payload_splits_long_lists():
    index = chunk_prs.chunk_payload(make_payload(), 8)
    by_repo = {entry["repo"]: entry for entry in index["repositories"]}
    assert [entry["count"] for entry in by_repo["vllm-project/vllm"]["chunks"]] == [8, 8, 1]
    assert [entry["count"] for entry in by_repo["ROCm/aiter"]["chunks"]] == [3]
    assert by_repo["ROCm/ATOM"]["chunks"] == []
    assert index["chunk_size"] == 8
    assert len(index["chunks"]) == 4


def test_chunk_files_contain_expected_prs():
    with tempfile.TemporaryDirectory() as directory:
        written, index = chunk_prs.write_chunks(make_payload(), Path(directory), 8)
        assert len(written) == 4

        first = json.loads((Path(directory) / "01-vllm-project__vllm.json").read_text())
        assert [pull["number"] for pull in first["pulls"]] == list(range(1, 9))

        second = json.loads((Path(directory) / "02-vllm-project__vllm.json").read_text())
        assert [pull["number"] for pull in second["pulls"]] == list(range(9, 17))

        third = json.loads((Path(directory) / "03-vllm-project__vllm.json").read_text())
        assert [pull["number"] for pull in third["pulls"]] == [17]

        saved_index = json.loads((Path(directory) / "index.json").read_text())
        assert saved_index == index


def test_chunk_size_below_one_is_rejected():
    try:
        chunk_prs.chunk_payload(make_payload(), 0)
    except ValueError:
        return
    raise AssertionError("chunk size below one should be rejected")


def test_repository_with_no_candidates_writes_no_chunks():
    with tempfile.TemporaryDirectory() as directory:
        payload = make_payload()
        payload["repositories"] = [entry for entry in payload["repositories"] if entry["repo"] == "ROCm/ATOM"]
        written, index = chunk_prs.write_chunks(payload, Path(directory), 8)
        assert written == []
        assert index["repositories"][0]["chunks"] == []
        assert (Path(directory) / "index.json").exists()
