#!/usr/bin/env python3
"""Fetch recently active pull requests for the vLLM ecosystem update skill."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REPOS_FILE = SKILL_DIR / "repos.json"
API = "https://api.github.com"
USER_AGENT = "vllm-ecosystem-update/1.0"
VLLM_RELEVANCE = re.compile(
  r"\b(?:amd|rocm|aiter|mi\d{3}[a-z]*|gfx\d+|hip|hipblas|rocblas|rccl|"
  r"composable[ -]kernel|flydsl|triton[- ]amd)\b",
  re.IGNORECASE,
)


def utc_time(value: str) -> dt.datetime:
  value = value.strip().replace("Z", "+00:00")
  parsed = dt.datetime.fromisoformat(value)
  if parsed.tzinfo is None:
    parsed = parsed.replace(tzinfo=dt.timezone.utc)
  return parsed.astimezone(dt.timezone.utc)


def token() -> str | None:
  for name in ("GH_TOKEN", "GITHUB_TOKEN"):
    if os.environ.get(name):
      return os.environ[name]
  try:
    result = subprocess.run(
      ["gh", "auth", "token"],
      check=True,
      capture_output=True,
      text=True,
    )
  except (FileNotFoundError, subprocess.CalledProcessError):
    return None
  return result.stdout.strip() or None


def get_json(url: str, auth_token: str | None) -> tuple[object, dict[str, str]]:
  headers = {
    "Accept": "application/vnd.github+json",
    "User-Agent": USER_AGENT,
    "X-GitHub-Api-Version": "2022-11-28",
  }
  if auth_token:
    headers["Authorization"] = f"Bearer {auth_token}"
  request = urllib.request.Request(url, headers=headers)
  with urllib.request.urlopen(request, timeout=60) as response:
    response_headers = {key.lower(): value for key, value in response.headers.items()}
    return json.load(response), response_headers


def next_link(headers: dict[str, str]) -> str | None:
  for part in headers.get("link", "").split(","):
    if 'rel="next"' not in part:
      continue
    return part[part.find("<") + 1 : part.find(">")]
  return None


def get_pages(url: str, auth_token: str | None) -> list[dict]:
  items: list[dict] = []
  while url:
    data, headers = get_json(url, auth_token)
    if not isinstance(data, list):
      raise TypeError(f"expected a list from {url}")
    items.extend(data)
    url = next_link(headers) or ""
  return items


def fetch_repo(
  repo: str,
  since: dt.datetime,
  until: dt.datetime,
  auth_token: str | None,
) -> dict:
  query = f"repo:{repo} is:pr updated:{since.date().isoformat()}..{until.date().isoformat()}"
  params = urllib.parse.urlencode({"q": query, "sort": "updated", "order": "desc", "per_page": 100})
  search_url = f"{API}/search/issues?{params}"
  candidates: list[dict] = []
  url = search_url
  while url:
    data, headers = get_json(url, auth_token)
    if not isinstance(data, dict):
      raise TypeError(f"expected an object from {url}")
    page = data.get("items", [])
    for candidate in page:
      updated = utc_time(candidate["updated_at"])
      if since <= updated < until:
        candidates.append(candidate)
    if page and utc_time(page[-1]["updated_at"]) < since:
      break
    url = next_link(headers) or ""

  selected = candidates
  if repo.lower() == "vllm-project/vllm":
    selected = []
    for candidate in candidates:
      labels = " ".join(label.get("name", "") for label in candidate.get("labels", []))
      haystack = "\n".join(
        (candidate.get("title") or "", candidate.get("body") or "", labels)
      )
      if VLLM_RELEVANCE.search(haystack):
        selected.append(candidate)

  pulls: list[dict] = []
  for candidate in selected:
    number = candidate["number"]
    pull_url = f"{API}/repos/{repo}/pulls/{number}"
    pull, _ = get_json(pull_url, auth_token)
    if not isinstance(pull, dict):
      continue
    files = get_pages(f"{pull_url}/files?per_page=100", auth_token)
    pulls.append(
      {
        "number": number,
        "title": pull.get("title"),
        "url": pull.get("html_url"),
        "state": pull.get("state"),
        "draft": pull.get("draft"),
        "author": (pull.get("user") or {}).get("login"),
        "created_at": pull.get("created_at"),
        "updated_at": pull.get("updated_at"),
        "closed_at": pull.get("closed_at"),
        "merged_at": pull.get("merged_at"),
        "base": (pull.get("base") or {}).get("ref"),
        "head": (pull.get("head") or {}).get("ref"),
        "labels": [label.get("name") for label in pull.get("labels", [])],
        "body": pull.get("body") or "",
        "commits": pull.get("commits"),
        "additions": pull.get("additions"),
        "deletions": pull.get("deletions"),
        "changed_files": pull.get("changed_files"),
        "files": [
          {
            "filename": item.get("filename"),
            "status": item.get("status"),
            "additions": item.get("additions"),
            "deletions": item.get("deletions"),
          }
          for item in files
        ],
      }
    )
  commit_params = urllib.parse.urlencode(
    {
      "since": since.isoformat().replace("+00:00", "Z"),
      "until": until.isoformat().replace("+00:00", "Z"),
      "per_page": 100,
    }
  )
  commits = get_pages(f"{API}/repos/{repo}/commits?{commit_params}", auth_token)
  branch_commits = [
    {
      "sha": item.get("sha"),
      "url": item.get("html_url"),
      "message": ((item.get("commit") or {}).get("message") or "").splitlines()[0],
      "author": ((item.get("author") or {}).get("login")),
      "authored_at": (((item.get("commit") or {}).get("author") or {}).get("date")),
      "committed_at": (((item.get("commit") or {}).get("committer") or {}).get("date")),
      "parent_count": len(item.get("parents", [])),
    }
    for item in commits
  ]
  return {
    "repo": repo,
    "status": "ok",
    "candidate_count": len(candidates),
    "enriched_count": len(selected),
    "pulls": pulls,
    "default_branch_commits": branch_commits,
  }


def main() -> int:
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--since", help="UTC ISO-8601 start (default: 24 hours before --until)")
  parser.add_argument("--until", help="UTC ISO-8601 exclusive end (default: now)")
  parser.add_argument("--repo", action="append", help="Only fetch this owner/repo; repeatable")
  parser.add_argument("--output", help="Write JSON to this path instead of stdout")
  args = parser.parse_args()

  until = utc_time(args.until) if args.until else dt.datetime.now(dt.timezone.utc)
  since = utc_time(args.since) if args.since else until - dt.timedelta(days=1)
  if since >= until:
    parser.error("--since must be earlier than --until")

  configured = json.loads(REPOS_FILE.read_text())["repositories"]
  repos = args.repo or [entry["repo"] for entry in configured]
  auth_token = token()
  result = {
    "since": since.isoformat().replace("+00:00", "Z"),
    "until": until.isoformat().replace("+00:00", "Z"),
    "authenticated": bool(auth_token),
    "repositories": [],
  }
  for repo in repos:
    try:
      result["repositories"].append(fetch_repo(repo, since, until, auth_token))
    except (OSError, TypeError, urllib.error.HTTPError, urllib.error.URLError) as error:
      result["repositories"].append(
        {
          "repo": repo,
          "status": "error",
          "error": str(error),
          "pulls": [],
          "default_branch_commits": [],
        }
      )

  rendered = json.dumps(result, indent=2) + "\n"
  if args.output:
    Path(args.output).write_text(rendered)
  else:
    sys.stdout.write(rendered)
  return 0 if all(repo["status"] == "ok" for repo in result["repositories"]) else 1


if __name__ == "__main__":
  raise SystemExit(main())
