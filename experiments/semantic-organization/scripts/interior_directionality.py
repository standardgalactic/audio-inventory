#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
from sklearn.model_selection import KFold

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

SEED = 42
FOLDS = 5
PERMUTATIONS = 2000
TRIMS = (0, 1, 2, 3, 4)
WINDOW = 3
MIN_SEGMENTS = 2 * max(TRIMS) + 2 * WINDOW

rng = np.random.default_rng(SEED)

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

recordings = {}

for rid, group in sorted(groups.items()):

    group.sort(
        key=lambda r: int(r["segment_index"])
    )

    if len(group) < MIN_SEGMENTS:
        continue

    recordings[rid] = normalize(
        vectors[
            [int(r["embedding_index"]) for r in group]
        ]
    )

ids = list(recordings)

splitter = KFold(
    n_splits=FOLDS,
    shuffle=True,
    random_state=SEED,
)

splits = list(splitter.split(ids))

signs = rng.choice(
    [-1.0, 1.0],
    size=(PERMUTATIONS, len(ids)),
)

representations = {}

for trim in TRIMS:

    displacements = []

    for rid in ids:

        X = recordings[rid]

        if trim:
            X = X[trim:-trim]

        opening = normalize(
            X[:WINDOW].mean(axis=0)
        )

        closing = normalize(
            X[-WINDOW:].mean(axis=0)
        )

        displacements.append(
            normalize(closing - opening)
        )

    representations[trim] = np.asarray(
        displacements
    )

def cross_validate(D):

    scores = np.zeros(len(D))
    null_scores = np.zeros(PERMUTATIONS)

    # Gram matrix permits efficient sign-flip
    # calculations without repeated vector fitting.

    G = D @ D.T

    for train, test in splits:

        direction = normalize(
            D[train].mean(axis=0)
        )

        scores[test] = D[test] @ direction

        train_signs = signs[:, train]
        test_signs = signs[:, test]

        G_train = G[np.ix_(train, train)]
        G_cross = G[np.ix_(test, train)]

        denominators = np.sqrt(
            np.maximum(
                np.sum(
                    (train_signs @ G_train)
                    * train_signs,
                    axis=1,
                ),
                1e-24,
            )
        )

        numerator = np.sum(
            (train_signs @ G_cross.T)
            * test_signs,
            axis=1,
        )

        null_scores += numerator / denominators

    null_scores /= len(D)

    observed = float(scores.mean())

    p = (
        1 + np.count_nonzero(
            null_scores >= observed - 1e-12
        )
    ) / (PERMUTATIONS + 1)

    return scores, null_scores, float(p)

summaries = []
rows = []

for trim, D in representations.items():

    scores, null, p = cross_validate(D)

    summary = {
        "trim_segments_each_end": trim,
        "nominal_words_removed_each_end": trim * 512,
        "eligible_recordings": len(ids),
        "mean_alignment": float(scores.mean()),
        "median_alignment": float(np.median(scores)),
        "positive_fraction": float(np.mean(scores > 0)),
        "null_mean": float(null.mean()),
        "null_std": float(null.std(ddof=1)),
        "permutation_p": p,
    }

    summaries.append(summary)

    for rid, score in zip(ids, scores):

        rows.append({
            "recording_id": rid,
            "trim_segments": trim,
            "directional_alignment": float(score),
        })

    print(json.dumps(summary, indent=2), flush=True)

with (
    DEST / "results/interior-directionality.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(rows[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(rows)

(
    DEST / "results/interior-directionality-summary.json"
).write_text(
    json.dumps(summaries, indent=2) + "\n"
)
