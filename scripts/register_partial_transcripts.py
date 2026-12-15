import csv
from pathlib import Path
from collections import defaultdict

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

clusters = read(
    "inventories/supplementary-clusters.tsv"
)

members = read(
    "inventories/supplementary-cluster-members.tsv"
)

pairs = read(
    "analysis/supplementary-variant-comparison.tsv"
)

index = defaultdict(set)

for r in members:
    index[r["lexical_sha256"]].add(r["cluster_id"])

cluster_index = {
    r["cluster_id"]: r for r in clusters
}

preferred = {
    "hollow-ai-writing": (
        "e60c8986fc47c4e31b8af870a399934502"
        "e15afa12c3b4436abae61cadb06f50",
        "TurboScribe 30-minute truncation; "
        "preferred complete transcript excludes "
        "apparent hallucinated terminal continuation",
    ),
    "data-centers-must-mimic-trees": (
        "a07297b00db60da89b1d28354ec80dd655"
        "6389bfcf8ef1aed564775a3644e355",
        "Short transcript terminates mid-exposition; "
        "long transcript contains coherent continuation "
        "and natural conversational conclusion",
    ),
    "ai-servers-fail-in-space": (
        "2574026354daa2679a7568ac00ad418712"
        "a9cbc0cc1b5f7d4e13f971642cfcea",
        "Short transcript terminates mid-exposition; "
        "long transcript contains coherent continuation "
        "and natural conversational conclusion",
    ),
}

families = defaultdict(set)

for r in pairs:
    if r["status"] != "possible-partial-transcript":
        continue

    title = r["filename_a"].lower()
    title = title.replace("_", "-")

    family = next(
        (name for name in preferred if name in title),
        None,
    )

    if family is None:
        continue

    families[family].update(
        index[r["lexical_hash_a"]]
    )
    families[family].update(
        index[r["lexical_hash_b"]]
    )

rows = []

for family, (lexical, evidence) in preferred.items():
    ids = families[family]

    assert len(ids) == 2, (family, ids)
    assert len(index[lexical]) == 1

    canonical = next(iter(index[lexical]))

    assert canonical in ids

    for cluster_id in sorted(ids):
        rows.append({
            "recording_family": family,
            "cluster_id": cluster_id,
            "preferred_cluster_id": canonical,
            "preferred_lexical_hash": lexical,
            "relationship": (
                "preferred-complete-transcript"
                if cluster_id == canonical
                else "partial-transcript"
            ),
            "association_status":
                "strongly-supported-common-recording",
            "evidence": evidence,
        })

    print(family)
    print("  Preferred:", canonical)
    print("  Associated clusters:", len(ids))

path = Path(
    "inventories/partial-transcript-associations.tsv"
)

with path.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(rows[0]),
        delimiter="\t",
    )
    writer.writeheader()
    writer.writerows(rows)

print()
print("Recording families:", len(families))
print("Associated clusters:", len(rows))
print("Redundant recording candidates:",
      len(rows) - len(families))
print("Output:", path)
