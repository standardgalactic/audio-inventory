import csv
import subprocess
from pathlib import Path

repo = Path.home() / "playfloor"
commit = "d399e1d"
source = "epistemology/The_Hidden_Curvature_of_Reality.mp3"
expected_blob = "595ae194f2054b6984bca83d87fbabad50346251"

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args],
        text=True,
    ).strip()

full_commit = git("rev-parse", commit)
audio_blob = git("rev-parse", f"{full_commit}:{source}")

assert audio_blob == expected_blob

row = {
    "recording_title": "The Hidden Curvature of Reality",
    "audio_blob_sha": audio_blob,
    "repository": "standardgalactic/playfloor",
    "source_path": source,
    "commit": full_commit,
    "author_date": git("show", "-s", "--format=%aI", full_commit),
    "committer_date": git("show", "-s", "--format=%cI", full_commit),
    "chronology_source": "historical-git-commit",
    "chronology_status": "earliest-known-publication",
}

output = Path("inventories/supplementary-publication-dates.tsv")

rows = []

if output.exists():
    with output.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))

rows = [
    r for r in rows
    if r["audio_blob_sha"] != audio_blob
]

rows.append(row)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(row), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

for key, value in row.items():
    print(f"{key}: {value}")

print("\nOutput:", output)
