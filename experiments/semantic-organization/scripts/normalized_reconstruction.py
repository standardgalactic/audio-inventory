#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization/results"

with (DEST / "sequence-reconstruction.tsv").open() as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)
individual = []

for row in rows:

    n = int(row["segment_count"])

    assert n > 2

    ordinal = float(row["pairwise_order_accuracy"])
    directed = float(row["directed_adjacency_recovery"])
    undirected = float(row["undirected_adjacency_recovery"])

    directed_null = 1 / n
    undirected_null = 2 / n

    result = {
        "recording_id": row["recording_id"],
        "trim_segments": int(row["trim_segments"]),
        "segment_count": n,
        "method": row["method"],
        "lambda": row["lambda"],
        "ordinal_recoverability": 2 * ordinal - 1,
        "directed_recoverability": (
            (directed - directed_null)
            / (1 - directed_null)
        ),
        "undirected_recoverability": (
            (undirected - undirected_null)
            / (1 - undirected_null)
        ),
    }

    key = (
        result["trim_segments"],
        result["method"],
        result["lambda"],
    )

    individual.append(result)
    groups[key].append(result)

summaries = []

metrics = (
    "ordinal_recoverability",
    "directed_recoverability",
    "undirected_recoverability",
)

for (trim, method, weight), records in groups.items():

    summary = {
        "trim_segments": trim,
        "method": method,
        "lambda": weight,
        "recordings": len(records),
    }

    for metric in metrics:

        values = np.asarray([
            r[metric] for r in records
        ])

        summary["mean_" + metric] = float(values.mean())
        summary["median_" + metric] = float(np.median(values))

    summaries.append(summary)

    print(
        f"{trim}\t{method:22s}\t{weight:5s}\t"
        f"{summary['mean_ordinal_recoverability']:+.6f}\t"
        f"{summary['mean_directed_recoverability']:+.6f}\t"
        f"{summary['mean_undirected_recoverability']:+.6f}"
    )

def write_tsv(path, records):

    with path.open("w", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(records[0]),
            delimiter="\t",
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerows(records)

write_tsv(
    DEST / "normalized-reconstruction.tsv",
    individual,
)

write_tsv(
    DEST / "normalized-reconstruction-summary.tsv",
    summaries,
)
