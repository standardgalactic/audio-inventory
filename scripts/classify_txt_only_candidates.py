import csv
from collections import Counter

source = "analysis/txt-only-lexical-comparison.tsv"

with open(source, encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

decisions = {
    1: ("archived-ai-exchange", "user-associated"),
    2: ("analytical-summary-collection", "mixed-source"),
    3: ("essay-reproduction", "user-authored"),
    4: ("essay-reproduction", "user-authored"),
    5: ("presentation-extraction", "third-party"),
    8: ("conversational-overview", "partial-turboscribe"),
    16: ("conversational-overview", "terminal-hallucination"),
    17: ("conversational-overview", "partial-transcript"),
    18: ("conversational-overview", "partial-turboscribe"),
    20: ("normalization-anomaly", "unresolved"),
    23: ("spoken-monologue", "probable-external"),
    24: ("written-document-derivative", "user-associated"),
    25: ("written-document-derivative", "user-associated"),
    26: ("latex-source-reproduction", "user-authored"),
    27: ("written-document-derivative", "user-associated"),
    28: ("written-document-derivative", "user-associated"),
    29: ("conversational-overview", "probable-partial-transcript"),
}

assert len(rows) == 29

assert rows[0]["filename"] == "How to Kill a Noiselord.txt"
assert rows[19]["filename"] == "The_Hidden_Curvature_of_Reality.txt"
assert rows[28]["filename"] == "why-ai-code-and-essays-fail.txt"

results = []

for i, r in enumerate(rows, 1):
    kind, condition = decisions.get(
        i, ("conversational-overview", "apparently-complete")
    )

    provenance = (
        "probable-user-directed-generation"
        if kind == "conversational-overview"
        else condition
    )

    results.append({
        "content_hash": r["content_hash"],
        "lexical_sha256": r["lexical_sha256"],
        "repository": r["repository"],
        "source_path": r["source_path"],
        "filename": r["filename"],
        "word_count": r["word_count"],
        "presentation_type": kind,
        "provenance_status": provenance,
        "transcript_condition": (
            condition
            if kind == "conversational-overview"
            else "not-assessed"
        ),
        "classification_method": "manual-opening-ending-inspection",
    })

output = "inventories/txt-only-classifications.tsv"

with open(output, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

print("CLASSIFICATIONS")

for kind, count in Counter(
    r["presentation_type"] for r in results
).most_common():
    print(f"{count:5d}  {kind}")

print("\nOutput:", output)
