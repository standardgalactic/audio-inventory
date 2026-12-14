import csv
import hashlib
import re
import unicodedata
from pathlib import Path
from collections import defaultdict, Counter

root = Path.cwd()

with (root / "inventories/transcript-catalogue.tsv").open() as f:
    catalogue = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)
cache = {}

def analyse(path):
    if path in cache:
        return cache[path]

    data = path.read_bytes()
    text = data.decode("utf-8-sig", errors="replace")

    normalized = unicodedata.normalize("NFKC", text)
    normalized = re.sub(r"\s+", " ", normalized).strip()

    words = re.findall(r"\b\w+\b", normalized)

    result = {
        "bytes": len(data),
        "characters": len(normalized),
        "words": len(words),
        "normalized_sha256": hashlib.sha256(
            normalized.encode("utf-8")
        ).hexdigest(),
    }

    cache[path] = result
    return result

for row in catalogue:
    if row["extension"].lower() != ".txt":
        continue

    path = root / row["blob_path"]

    if not path.is_file():
        continue

    key = (row["host"], row["original_filename"])

    groups[key].append({
        **row,
        **analyse(path),
    })

results = []

for (host, original), variants in groups.items():
    byte_hashes = {
        (r["hash_algorithm"], r["content_hash"])
        for r in variants
    }

    normalized_hashes = {
        r["normalized_sha256"] for r in variants
    }

    counts = [r["words"] for r in variants]
    shortest = min(counts)
    longest = max(counts)

    duration = float(variants[0]["duration_seconds"] or 0)

    results.append({
        "host": host,
        "original_filename": original,
        "chronology_time": variants[0]["chronology_time"],
        "duration_seconds": duration,
        "txt_associations": len(variants),
        "distinct_blob_ids": len(byte_hashes),
        "distinct_normalized_texts": len(normalized_hashes),
        "minimum_words": shortest,
        "maximum_words": longest,
        "length_ratio": round(longest / max(shortest, 1), 3),
        "minimum_wpm": round(shortest * 60 / duration, 1)
            if duration else 0,
        "maximum_wpm": round(longest * 60 / duration, 1)
            if duration else 0,
    })

results.sort(key=lambda r: (
    r["chronology_time"],
    r["host"],
    r["original_filename"],
))

destination = root / "analysis/transcript-variants.tsv"

with destination.open("w") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
    )
    writer.writeheader()
    writer.writerows(results)

print("Recordings with TXT transcripts:", len(results))
print("TXT associations:", sum(
    r["txt_associations"] for r in results
))
print("Distinct TXT blobs inspected:", len(cache))

print("\nNormalized textual variants per recording:")

distribution = Counter(
    r["distinct_normalized_texts"] for r in results
)

for count, frequency in sorted(distribution.items()):
    print(f"  {count} variant(s): {frequency} recordings")

print("\nRecordings with multiple textual variants:",
      sum(r["distinct_normalized_texts"] > 1 for r in results))

print("\nLargest discrepancies in transcript length:")

for r in sorted(
    results,
    key=lambda r: r["length_ratio"],
    reverse=True,
)[:20]:
    print(
        f'{r["length_ratio"]:8.2f}x  '
        f'{r["minimum_words"]:7d} - '
        f'{r["maximum_words"]:7d} words  '
        f'{r["original_filename"]}'
    )

print("\nHighest apparent speaking rates:")

for r in sorted(
    results,
    key=lambda r: r["maximum_wpm"],
    reverse=True,
)[:20]:
    print(
        f'{r["maximum_wpm"]:8.1f} wpm  '
        f'{r["original_filename"]}'
    )

print("\nWritten:", destination)
