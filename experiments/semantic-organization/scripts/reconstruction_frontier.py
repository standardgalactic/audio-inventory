#!/usr/bin/env python3

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization/results"

with (DEST / "sequence-reconstruction-summary.tsv").open() as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

objectives = (
    "mean_pairwise_order_accuracy",
    "mean_directed_adjacency_recovery",
)

def dominates(a, b):

    av = [float(a[k]) for k in objectives]
    bv = [float(b[k]) for k in objectives]

    return (
        all(x >= y for x, y in zip(av, bv))
        and any(x > y for x, y in zip(av, bv))
    )

results = []

for trim in (0, 2, 4):

    group = [
        r for r in rows
        if int(r["trim_segments"]) == trim
    ]

    print(f"\nPARETO FRONTIER: trim={trim}")

    for row in group:

        dominators = [
            other for other in group
            if dominates(other, row)
        ]

        result = {
            "trim_segments": trim,
            "method": row["method"],
            "lambda": row["lambda"],
            "ordinal_accuracy": row[objectives[0]],
            "directed_adjacency": row[objectives[1]],
            "dominated": int(bool(dominators)),
            "dominator_count": len(dominators),
        }

        results.append(result)

        if not dominators:

            print(
                f"{row['method']:22s} "
                f"{row['lambda']:>5s} "
                f"order={float(row[objectives[0]]):.6f} "
                f"adjacency={float(row[objectives[1]]):.6f}"
            )

with (DEST / "reconstruction-frontier.tsv").open(
    "w", newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)
