import csv
from collections import defaultdict, Counter
from pathlib import Path


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


comparisons = read_tsv(
    "analysis/txt-only-reference-reconciliation.tsv"
)

classifications = read_tsv(
    "inventories/txt-only-classifications.tsv"
)

groups = defaultdict(list)

for r in comparisons:
    groups[r["candidate_hash"]].append(r)

candidates = {
    r["content_hash"]: r
    for r in classifications
    if r["presentation_type"] == "conversational-overview"
}

assert set(groups) == set(candidates)

rows = []

for sha, candidate in candidates.items():
    matches = groups[sha]

    best = max(
        matches,
        key=lambda r: (
            max(
                float(r["candidate_coverage"]),
                float(r["reference_coverage"]),
            ),
            float(r["lexical_similarity"]),
        ),
    )

    assert best["reference_population"] == "supplementary"

    similarity = float(best["lexical_similarity"])
    coverage = float(best["candidate_coverage"])

    if similarity >= 0.98:
        relationship = "alternate-transcription"

    elif (
        coverage >= 0.95
        and int(best["candidate_words"])
        < int(best["reference_words"])
    ):
        relationship = "partial-transcription"

    else:
        raise ValueError(
            f"Unresolved candidate: {candidate['filename']}"
        )

    rows.append({
        "content_hash": sha,
        "lexical_sha256": candidate["lexical_sha256"],
        "repository": candidate["repository"],
        "source_path": candidate["source_path"],
        "filename": candidate["filename"],
        "word_count": candidate["word_count"],
        "supplementary_recording_id": best["reference_identity"],
        "reference_hash": best["reference_hash"],
        "reference_filename": best["reference_filename"],
        "reference_lexical_hash": best["reference_lexical_hash"],
        "relationship": relationship,
        "lexical_similarity": best["lexical_similarity"],
        "candidate_coverage": best["candidate_coverage"],
        "reference_coverage": best["reference_coverage"],
        "association_method": "lexical-sequence-alignment",
        "association_status": "strongly-supported-common-recording",
    })

output = Path("inventories/txt-only-recording-aliases.tsv")

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

print("Registered transcript aliases:", len(rows))

for kind, count in Counter(
    r["relationship"] for r in rows
).most_common():
    print(f"{count:4d}  {kind}")

print(
    "Distinct supplementary recording identities:",
    len({r["supplementary_recording_id"] for r in rows}),
)

print("Additional recordings: 0")
print("Output:", output)
