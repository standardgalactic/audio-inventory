#!/usr/bin/env python3

import csv
import hashlib
import subprocess
import time
from pathlib import Path

root = Path("inventories")
manifest = root / "github-transcripts-unique.tsv"

store = Path("blobs")
store.mkdir(exist_ok=True)

with manifest.open() as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

def git_blob_sha(data):
    header = f"blob {len(data)}\0".encode()
    return hashlib.sha1(header + data).hexdigest()

downloaded = 0
skipped = 0
failed = 0

with (root / "transcript-retrieval-failures.tsv").open("a") as log:

    for i, row in enumerate(rows, 1):

        sha = row["blob_sha"]
        repo = row["repository"]

        destination = store / sha[:2] / sha

        if destination.exists():
            if git_blob_sha(destination.read_bytes()) == sha:
                skipped += 1
                continue

        print(
            f"[{i}/{len(rows)}] "
            f"{repo}/{row['path']}",
            flush=True
        )

        result = subprocess.run(
            [
                "gh", "api",
                f"repos/{repo}/git/blobs/{sha}",
                "-H",
                "Accept: application/vnd.github.raw+json"
            ],
            capture_output=True
        )

        if result.returncode != 0:
            error = result.stderr.decode(
                errors="replace"
            ).strip()

            print(f"  FAILED: {error}")

            log.write(
                f"{repo}\t{sha}\t{row['path']}\t"
                f"{error.replace(chr(10), ' ')}\n"
            )
            log.flush()

            failed += 1

            if (
                "rate limit" in error.lower()
                or "HTTP 429" in error
            ):
                print("Rate limit reached. Resume later.")
                break

            continue

        data = result.stdout

        if git_blob_sha(data) != sha:
            print("  FAILED: blob hash mismatch")
            log.write(
                f"{repo}\t{sha}\t{row['path']}"
                "\tHash mismatch\n"
            )
            log.flush()
            failed += 1
            continue

        destination.parent.mkdir(
            parents=True, exist_ok=True
        )

        temporary = destination.with_suffix(".tmp")
        temporary.write_bytes(data)
        temporary.replace(destination)

        downloaded += 1

        time.sleep(0.25)

print()
print("RETRIEVAL SUMMARY")
print("=" * 50)
print(f"Manifest entries: {len(rows):,}")
print(f"Downloaded:       {downloaded:,}")
print(f"Already present:  {skipped:,}")
print(f"Failed:           {failed:,}")
