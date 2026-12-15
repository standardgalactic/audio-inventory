#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (
    DEST / "inventories/embedding-segments.tsv"
).open() as f:
    segments = list(csv.DictReader(f, delimiter="\t"))

with (
    DEST / "inventories/embedding-recordings.tsv"
).open() as f:
    records = {
        r["recording_id"]: r
        for r in csv.DictReader(f, delimiter="\t")
    }

vectors = np.load(
    DEST / "embeddings/segment-embeddings.npy"
).astype(np.float64)

vectors /= np.linalg.norm(
    vectors, axis=1, keepdims=True
)

groups = defaultdict(list)

for row in segments:
    groups[row["recording_id"]].append(row)

results = []

for rid, group in groups.items():

    group.sort(
        key=lambda r: int(r["segment_index"])
    )

    X = vectors[
        [int(r["embedding_index"]) for r in group]
    ]

    n = len(X)

    if n < 8:
        continue

    S = X @ X.T

    baseline = float(
        S[np.triu_indices(n, k=1)].mean()
    )

    opening_closing = float(
        S[0, -1]
    )

    boundary_similarity = float(
        S[:3, -3:].mean()
    )

    # Compare with other non-overlapping windows
    # having similar separation.

    controls = []

    for i in range(n - 2):
        for j in range(i + 3, n - 2):

            if i == 0 and j == n - 3:
                continue

            if j - i >= n - 5:

                controls.append(
                    S[i:i+3, j:j+3].mean()
                )

    control = float(np.mean(controls))

    results.append({
        "recording_id": rid,
        "title": records[rid]["title"],
        "segment_count": n,
        "random_pair_similarity": baseline,
        "opening_closing_similarity": opening_closing,
        "opening_closing_excess": (
            opening_closing - baseline
        ),
        "boundary_window_similarity": boundary_similarity,
        "boundary_window_excess": (
            boundary_similarity - baseline
        ),
        "long_distance_control": control,
        "boundary_specific_excess": (
            boundary_similarity - control
        ),
    })

with (
    DEST / "results/boundary-recurrence.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)

summary = {
    "eligible_recordings": len(results),
    "minimum_segments": 8,
    "boundary_window_segments": 3,
}

for field in (
    "opening_closing_excess",
    "boundary_window_excess",
    "boundary_specific_excess",
):

    values = np.asarray([
        r[field] for r in results
    ])

    summary[field] = {
        "mean": float(values.mean()),
        "median": float(np.median(values)),
        "positive_fraction": float(
            np.mean(values > 0)
        ),
    }

(DEST / "results/boundary-recurrence-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print(json.dumps(summary, indent=2))
