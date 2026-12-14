import csv
import re
import unicodedata
from pathlib import Path
from collections import defaultdict

def normalize(filename):
    stem = Path(filename).stem
    stem = re.sub(r"\s*\(\d+\)$", "", stem)
    stem = unicodedata.normalize("NFKC", stem).casefold()
    stem = stem.replace("judgement", "judgment")

    return "".join(
        c for c in stem
        if c.isalnum()
        or unicodedata.category(c).startswith("M")
    )

groups = defaultdict(list)

with open("inventories/github-media.tsv") as f:
    for r in csv.DictReader(f, delimiter="\t"):
        if r["extension"].lower() not in {
            ".mp3", ".m4a", ".wav", ".ogg", ".opus"
        }:
            continue

        if int(r["size_bytes"] or 0) == 0:
            continue

        groups[r["blob_sha"]].append(r)

results = []
alias_groups = 0

for digest, rows in sorted(groups.items()):
    titles = {
        normalize(r["filename"]) for r in rows
    }

    if len(titles) < 2:
        continue

    alias_groups += 1

    print("\n" + "=" * 70)
    print("Audio hash:", digest)
    print("Size:", rows[0]["size_bytes"])
    print("Distinct normalized titles:", len(titles))

    for r in rows:
        print(r["repository"], r["path"], sep="\t")

        results.append({
            "audio_blob_sha": digest,
            "size_bytes": r["size_bytes"],
            "normalized_title": normalize(r["filename"]),
            "repository": r["repository"],
            "audio_path": r["path"],
            "filename": r["filename"],
        })

fields = [
    "audio_blob_sha",
    "size_bytes",
    "normalized_title",
    "repository",
    "audio_path",
    "filename",
]

with open(
    "analysis/cross-title-audio-duplicates.tsv",
    "w",
    encoding="utf-8",
) as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

print("\nSUMMARY")
print("Distinct audio blobs:", len(groups))
print("Cross-title duplicate groups:", alias_groups)
print("Publication associations:", len(results))
