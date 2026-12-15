#!/usr/bin/env python3

import csv
from collections import defaultdict, Counter
from datetime import datetime, timezone
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def date(value):
    return datetime.fromisoformat(value).astimezone(
        timezone.utc
    )

families = read(
    "inventories/supplementary-chronology-survey.tsv"
)

events = read(
    "inventories/supplementary-git-history-events.tsv"
)

groups = defaultdict(list)

for r in events:
    groups[r["recording_family_id"]].append(r)

fields = [
    "recording_family_id",
    "representative_filename",
    "historical_events",
    "historical_repositories",
    "earliest_author_date",
    "earliest_author_commit",
    "earliest_author_repository",
    "earliest_author_path",
    "earliest_author_blob",
    "earliest_committer_date",
    "earliest_committer_commit",
    "earliest_committer_repository",
    "earliest_committer_path",
    "earliest_committer_blob",
    "chronology_status",
]

rows = []
counts = Counter()

for family in families:

    cid = family["cluster_id"]
    history = groups[cid]

    row = {
        "recording_family_id": cid,
        "representative_filename":
            family["representative_filename"],
        "historical_events": len(history),
        "historical_repositories": len({
            r["repository"] for r in history
        }),
    }

    if history:

        for kind in ("author", "committer"):

            first = min(
                history,
                key=lambda r: (
                    date(r[f"{kind}_date"]),
                    r["repository"],
                    r["commit"],
                    r["historical_path"],
                ),
            )

            row.update({
                f"earliest_{kind}_date":
                    date(first[f"{kind}_date"]).isoformat(),
                f"earliest_{kind}_commit":
                    first["commit"],
                f"earliest_{kind}_repository":
                    first["repository"],
                f"earliest_{kind}_path":
                    first["historical_path"],
                f"earliest_{kind}_blob":
                    first["content_hash"],
            })

        status = "historical-git-evidence"

    else:
        status = "chronology-unresolved"

    row["chronology_status"] = status
    counts[status] += 1
    rows.append(row)

rows.sort(
    key=lambda r: (
        not bool(r.get("earliest_author_date")),
        r.get("earliest_author_date", ""),
        r["representative_filename"],
    )
)

output = Path(
    "inventories/supplementary-historical-chronology.tsv"
)

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        delimiter="\t",
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(rows)

print("SUPPLEMENTARY HISTORICAL CHRONOLOGY")
print()

for status, count in sorted(counts.items()):
    print(f"{status}: {count}")

print("\nEARLIEST 20 RECORDING FAMILIES")

for r in rows[:20]:
    print(
        r.get("earliest_author_date", ""),
        r.get("earliest_committer_date", ""),
        r["representative_filename"],
        r.get("earliest_author_repository", ""),
        sep="\t",
    )

print("\nANNUAL DISTRIBUTION")

years = Counter(
    r["earliest_author_date"][:4]
    for r in rows
    if r.get("earliest_author_date")
)

for year, count in sorted(years.items()):
    print(year, count)

print("\nUNRESOLVED RECORDINGS")

for r in rows:
    if r["chronology_status"] == "chronology-unresolved":
        print(r["representative_filename"])

print()
print("Output:", output)
