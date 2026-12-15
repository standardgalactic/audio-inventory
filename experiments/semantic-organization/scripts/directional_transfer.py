#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
from sklearn.model_selection import KFold

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

TRIMS = (0, 1, 2, 3, 4)
WINDOW = 3
MIN_SEGMENTS = 14

with (
    DEST / "inventories/embedding-segments.tsv"
).open(encoding="utf-8") as f:
    segments = list(csv.DictReader(f, delimiter="\t"))

vectors = np.load(
    DEST / "embeddings/segment-embeddings.npy"
).astype(np.float64)

groups = defaultdict(list)

for row in segments:
    groups[row["recording_id"]].append(row)

def normalize(x):
    norm = np.linalg.norm(
        x, axis=-1, keepdims=True
    )

    if np.any(norm < 1e-12):
        raise ValueError("Zero-length vector")

    return x / norm

recordings = []

for rid, group in sorted(groups.items()):

    group.sort(
        key=lambda r: int(r["segment_index"])
    )

    if len(group) < MIN_SEGMENTS:
        continue

    recordings.append(
        normalize(
            vectors[
                [int(r["embedding_index"]) for r in group]
            ]
        )
    )

D = {}

for trim in TRIMS:

    values = []

    for X in recordings:

        if trim:
            X = X[trim:-trim]

        values.append(
            normalize(
                normalize(X[-WINDOW:].mean(axis=0))
                - normalize(X[:WINDOW].mean(axis=0))
            )
        )

    D[trim] = np.asarray(values)

splits = list(
    KFold(
        n_splits=5,
        shuffle=True,
        random_state=42,
    ).split(recordings)
)

results = []

for training_trim in TRIMS:

    for testing_trim in TRIMS:

        scores = np.zeros(len(recordings))

        for train, test in splits:

            direction = normalize(
                D[training_trim][train].mean(axis=0)
            )

            scores[test] = (
                D[testing_trim][test] @ direction
            )

        results.append({
            "training_trim": training_trim,
            "testing_trim": testing_trim,
            "recordings": len(recordings),
            "mean_alignment": float(scores.mean()),
            "median_alignment": float(np.median(scores)),
            "positive_fraction": float(np.mean(scores > 0)),
        })

with (
    DEST / "results/directional-transfer.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)

print("Recordings:", len(recordings))
print()
print("Train/Test\t" + "\t".join(map(str, TRIMS)))

for training_trim in TRIMS:

    values = [
        r["mean_alignment"]
        for r in results
        if r["training_trim"] == training_trim
    ]

    print(
        str(training_trim) + "\t\t"
        + "\t".join(f"{v:+.6f}" for v in values)
    )
