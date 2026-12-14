#!/usr/bin/env python3

import csv
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache" / "github-trees"
CACHE.mkdir(parents=True, exist_ok=True)

EXTENSIONS = {
    ".mp3", ".m4a", ".wav", ".ogg", ".opus",
    ".vtt", ".srt", ".txt",
}

if len(sys.argv) != 2:
    sys.exit("Usage: scan_github_media.py repository-list.txt")

def api(endpoint):
    result = subprocess.run(
        ["gh", "api", endpoint],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)

repos = []

for line in Path(sys.argv[1]).read_text().splitlines():
    repo = line.strip()

    if not repo or repo.startswith("#"):
        continue

    repo = repo.removeprefix("https://github.com/")
    repo = repo.removesuffix(".git").rstrip("/")

    if "/" not in repo:
        repo = "standardgalactic/" + repo

    repos.append(repo)

repos = sorted(set(repos))
rows = []
coverage = []
private_count = 0
failed_count = 0

for i, repo in enumerate(repos, 1):
    cache = CACHE / (repo.replace("/", "__") + ".json")

    print(f"[{i}/{len(repos)}] {repo}", flush=True)

    try:
        info = api(f"repos/{repo}")

        if info.get("private") or info.get("visibility") != "public":
            private_count += 1
            print("  Skipping non-public repository")
            continue

        if cache.exists():
            data = json.loads(cache.read_text())
        else:
            data = api(
                f"repos/{repo}/git/trees/HEAD?recursive=1"
            )

            if "tree" not in data:
                raise ValueError("Missing tree")

            cache.write_text(
                json.dumps(data, ensure_ascii=False),
                encoding="utf-8"
            )

            time.sleep(0.25)

        truncated = data.get("truncated", False)
        status = "truncated" if truncated else "ok"

        coverage.append([
            repo, status, data.get("sha", "")
        ])

        if truncated:
            print("  WARNING: truncated tree")

        count = 0

        for item in data.get("tree", []):
            if item.get("type") != "blob":
                continue

            path = item["path"]
            extension = Path(path).suffix.lower()

            if extension not in EXTENSIONS:
                continue

            rows.append([
                repo,
                data.get("sha", ""),
                path,
                Path(path).name,
                extension,
                item.get("size", ""),
                item.get("sha", ""),
            ])

            count += 1

        print(f"  {count} candidate files", flush=True)

    except Exception as e:
        failed_count += 1
        print(f"  ERROR: {e}", flush=True)

output = ROOT / "inventories" / "github-media.tsv"

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f, delimiter="\t")
    writer.writerow([
        "repository",
        "tree_sha",
        "path",
        "filename",
        "extension",
        "size_bytes",
        "blob_sha",
    ])
    writer.writerows(rows)

with (ROOT / "inventories" / "github-coverage.tsv").open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.writer(f, delimiter="\t")
    writer.writerow(["repository", "status", "tree_sha"])
    writer.writerows(coverage)

print("\nSCAN SUMMARY")
print("=" * 60)
print("Repositories supplied:", len(repos))
print("Public trees retrieved:", len(coverage))
print("Private repositories skipped:", private_count)
print("Failed repositories:", failed_count)
print("Candidate media files:", len(rows))
print("Output:", output)
