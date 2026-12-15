#!/usr/bin/env python3

import csv
import os
import subprocess
from collections import defaultdict, Counter
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

targets = read(
    "inventories/supplementary-history-targets-expanded.tsv"
)

by_hash = defaultdict(set)

for r in targets:
    by_hash[r["content_hash"]].add(
        r["recording_family_id"]
    )

repositories = sorted({
    r["repository"] for r in targets
})

env = {
    **os.environ,
    "GIT_NO_LAZY_FETCH": "1",
    "GIT_OPTIONAL_LOCKS": "0",
}

fields = [
    "recording_family_id",
    "content_hash",
    "repository",
    "historical_path",
    "commit",
    "author_date",
    "committer_date",
    "change_status",
    "commit_subject",
]

events = {}
coverage = []
counts = Counter()

def locate(repository):
    name = repository.split("/")[-1]

    local = Path.home() / name

    if (local / ".git").exists():
        return local

    cached = (
        Path("cache/history-repositories")
        / f"{name}.git"
    )

    if cached.is_dir():
        return cached

    return None

def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args],
        env=env,
    )

for i, repository in enumerate(repositories, 1):

    print(
        f"[{i}/{len(repositories)}] {repository}",
        flush=True,
    )

    repo = locate(repository)

    if repo is None:
        coverage.append({
            "repository": repository,
            "reachable_commits": "",
            "shallow": "",
            "matched_events": 0,
            "scan_status": "repository-unavailable",
        })
        counts["repository-unavailable"] += 1
        continue

    commit_count = int(
        git(repo, "rev-list", "--all", "--count")
    )

    shallow = git(
        repo,
        "rev-parse",
        "--is-shallow-repository",
    ).decode().strip()

    command = [
        "git", "-C", str(repo),
        "log",
        "--all",
        "--root",
        "-m",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "--no-ext-diff",
        "--no-color",
        "--format=%x00COMMIT%x00%H%x00%aI%x00%cI%x00%s",
        "-z",
    ]

    result = subprocess.run(
        command,
        env=env,
        capture_output=True,
        check=True,
    )

    tokens = result.stdout.split(b"\0")

    commit = author = committer = subject = ""
    matched = 0
    j = 0

    while j < len(tokens):

        token = tokens[j].strip(b"\n")

        if token == b"COMMIT":
            commit = tokens[j + 1].decode()
            author = tokens[j + 2].decode()
            committer = tokens[j + 3].decode()
            subject = tokens[j + 4].decode(
                "utf-8", errors="replace"
            )
            j += 5
            continue

        if not token.startswith(b":"):
            j += 1
            continue

        parts = token.split()

        if len(parts) != 5:
            raise RuntimeError(
                f"Unexpected raw diff: {token!r}"
            )

        old_mode, new_mode, old_sha, new_sha, status = parts

        historical_path = tokens[j + 1].decode(
            "utf-8", errors="replace"
        )

        j += 2

        sha = new_sha.decode()

        if sha not in by_hash:
            continue

        if old_sha == new_sha:
            continue

        for cid in by_hash[sha]:

            key = (
                cid,
                repository,
                commit,
                historical_path,
                sha,
            )

            if key in events:
                continue

            events[key] = {
                "recording_family_id": cid,
                "content_hash": sha,
                "repository": repository,
                "historical_path": historical_path,
                "commit": commit,
                "author_date": author,
                "committer_date": committer,
                "change_status": status.decode(),
                "commit_subject": subject,
            }

            matched += 1

    coverage.append({
        "repository": repository,
        "reachable_commits": commit_count,
        "shallow": shallow,
        "matched_events": matched,
        "scan_status": "scanned",
    })

    counts["scanned"] += 1

    print(
        f"  {commit_count} commits; "
        f"{matched} matched events",
        flush=True,
    )

def write(path, rows, fields):
    with open(
        path, "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fields,
            delimiter="\t",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)

rows = sorted(
    events.values(),
    key=lambda r: (
        r["recording_family_id"],
        r["author_date"],
        r["repository"],
        r["historical_path"],
    ),
)

write(
    "inventories/supplementary-git-history-events.tsv",
    rows,
    fields,
)

write(
    "inventories/supplementary-git-history-coverage.tsv",
    coverage,
    [
        "repository",
        "reachable_commits",
        "shallow",
        "matched_events",
        "scan_status",
    ],
)

covered = {
    r["recording_family_id"] for r in rows
}

print("\nSUPPLEMENTARY GIT HISTORY")
print()
print("Repositories scanned:", counts["scanned"])
print("Unavailable repositories:",
      counts["repository-unavailable"])
print("Historical events:", len(rows))
print("Distinct historical blobs:", len({
    r["content_hash"] for r in rows
}))
print("Recording families represented:", len(covered))

print("\nOutput:")
print("inventories/supplementary-git-history-events.tsv")
print("inventories/supplementary-git-history-coverage.tsv")
