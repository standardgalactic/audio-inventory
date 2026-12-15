import csv
import hashlib
from pathlib import Path
from collections import defaultdict, Counter

from transcript_normalization import read_words

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

known = defaultdict(list)

for r in read("inventories/canonical-transcripts.tsv"):
    known[r["lexical_sha256"]].append((
        "primary",
        r["original_filename"],
    ))

for r in read(
    "analysis/supplementary-primary-comparison.tsv"
):
    known[r["lexical_sha256"]].append((
        "supplementary",
        r["filename"],
    ))

rows = read("inventories/txt-only-remaining.tsv")

counts = Counter()
results = []

for r in rows:
    if not int(r["signal_count"]):
        continue

    sha = r["blob_sha"]
    path = Path("blobs") / sha[:2] / sha

    if not path.is_file():
        counts["unavailable"] += 1
        continue

    words = read_words(path, ".txt")

    lexical = hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

    matches = sorted(set(known.get(lexical, [])))

    status = (
        "exact-lexical-match"
        if matches
        else "requires-inspection"
    )

    counts[status] += 1

    results.append({
        "repository": r["repository"],
        "source_path": r["source_path"],
        "filename": r["filename"],
        "content_hash": sha,
        "lexical_sha256": lexical,
        "word_count": len(words),
        "status": status,
        "matched_sources": "|".join(
            f"{kind}:{name}"
            for kind, name in matches
        ),
    })

    print("\n" + "=" * 76)
    print("Filename:", r["filename"])
    print("Repository:", r["repository"])
    print("Words:", len(words))
    print("Status:", status)
    print("Content hash:", sha)

    if matches:
        for kind, name in matches:
            print("Match:", kind, name)
        continue

    print("\nOPENING:")
    print(" ".join(words[:200]))

    print("\nENDING:")
    print(" ".join(words[-100:]))

output = Path("analysis/txt-only-lexical-comparison.tsv")

if results:
    with output.open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(results[0]),
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(results)

print("\n" + "=" * 76)
print("SUMMARY")

for status, count in counts.items():
    print(f"{count:6d}  {status}")

print("Output:", output)
