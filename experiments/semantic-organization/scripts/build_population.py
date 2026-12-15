#!/usr/bin/env python3

import csv
import hashlib
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

sys.path.insert(0, str(ROOT / "scripts"))

from transcript_normalization import (
    extract_text,
    tokenize,
    lexical_hash,
)

def read(name):
    with (ROOT / "inventories" / name).open(
        encoding="utf-8"
    ) as f:
        return list(csv.DictReader(f, delimiter="\t"))

chronology = read("unified-recording-chronology.tsv")
primary = read("canonical-transcripts.tsv")
clusters = read("supplementary-clusters.tsv")
members = read("supplementary-cluster-members.tsv")

primary_map = {
    r["recording_id"]: r for r in primary
}

cluster_map = {
    r["cluster_id"]: r for r in clusters
}

member_map = {}

for r in members:
    member_map.setdefault(r["cluster_id"], []).append(r)

supplementary_dir = ROOT / "corpus/supplementary"
supplementary_dir.mkdir(parents=True, exist_ok=True)

rows = []
errors = []
counts = Counter()

for record in chronology:

    rid = record["recording_id"]
    population = record["population"]
    expected_hash = record["canonical_transcript_hash"]
    expected_words = int(record["word_count"])

    if population == "primary":

        source = primary_map[rid]
        path = ROOT / source["analytical_path"]

        if not path.is_file():
            errors.append((rid, "missing-primary-text"))
            continue

        text = path.read_text(encoding="utf-8")

        source_hash = source["content_hash"]
        source_repository = source["repository"]
        source_path = source["source_path"]

    else:

        cluster = cluster_map[rid]

        candidates = [
            r for r in member_map[rid]
            if r["lexical_sha256"] == expected_hash
        ]

        candidates.sort(
            key=lambda r: (
                not r["source_path"].lower().endswith(".txt"),
                r["repository"].endswith("/flyxion-corpus"),
                r["repository"],
                r["source_path"],
            )
        )

        selected = None

        for candidate in candidates:

            sha = candidate["content_hash"]
            blob = ROOT / "blobs" / sha[:2] / sha

            if not blob.is_file():
                continue

            raw = blob.read_bytes()

            digest = hashlib.sha1(
                f"blob {len(raw)}\0".encode() + raw
            ).hexdigest()

            if digest != sha:
                continue

            extension = Path(
                candidate["source_path"]
            ).suffix.lower()

            text = extract_text(
                raw.decode("utf-8-sig", errors="replace"),
                extension,
            ).strip()

            if lexical_hash(tokenize(text)) != expected_hash:
                continue

            selected = candidate
            break

        if selected is None:
            errors.append(
                (rid, "no-verified-supplementary-text")
            )
            continue

        path = supplementary_dir / f"{rid}.txt"

        path.write_text(
            text + "\n",
            encoding="utf-8",
        )

        source_hash = selected["content_hash"]
        source_repository = selected["repository"]
        source_path = selected["source_path"]

    words = tokenize(text)
    actual_hash = lexical_hash(words)

    if actual_hash != expected_hash:
        errors.append((rid, "lexical-hash-mismatch"))
        continue

    if len(words) != expected_words:
        errors.append((
            rid,
            f"word-count-mismatch:{len(words)}:{expected_words}"
        ))
        continue

    rows.append({
        "recording_id": rid,
        "population": population,
        "title": record["recording_title"],
        "chronology_time": record["chronology_time"],
        "chronology_source": record["chronology_source"],
        "duration_seconds": record["duration_seconds"],
        "word_count": len(words),
        "whitespace_words": len(text.split()),
        "lexical_sha256": actual_hash,
        "analytical_sha256": hashlib.sha256(
            path.read_bytes()
        ).hexdigest(),
        "analytical_path": str(path.relative_to(ROOT)),
        "source_content_hash": source_hash,
        "source_repository": source_repository,
        "source_path": source_path,
    })

    counts[population] += 1

print("SEMANTIC POPULATION VERIFICATION")
print()

for name, count in sorted(counts.items()):
    print(f"{name}: {count}")

print("Verified recordings:", len(rows))
print("Verification errors:", len(errors))

if errors:
    for rid, error in errors:
        print(rid, error, sep="\t")

    raise SystemExit(
        "Population verification failed."
    )

assert len(rows) == 850
assert counts["primary"] == 748
assert counts["supplementary"] == 102
assert len({r["recording_id"] for r in rows}) == 850

output = DEST / "inventories/population.tsv"

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(rows[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(rows)

print("Lexical words:", f"{sum(r['word_count'] for r in rows):,}")
print("Whitespace words:", f"{sum(r['whitespace_words'] for r in rows):,}")
print("Output:", output)
