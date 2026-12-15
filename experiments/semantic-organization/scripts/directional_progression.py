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
MIN_SEGMENTS = 8
WINDOW = 3
FOLDS = 5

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
    norm = np.linalg.norm(x)

    if norm == 0:
        raise ValueError("Zero-length vector")

    return x / norm

ids = []
displacements = []

for rid, group in sorted(groups.items()):

    group.sort(
        key=lambda r: int(r["segment_index"])
    )

    if len(group) < MIN_SEGMENTS:
        continue

    X = vectors[
        [int(r["embedding_index"]) for r in group]
    ]

    opening = normalize(
        X[:WINDOW].mean(axis=0)
    )

    closing = normalize(
        X[-WINDOW:].mean(axis=0)
    )

    displacement = closing - opening

    if np.linalg.norm(displacement) < 1e-12:
        continue

    ids.append(rid)

    displacements.append(
        normalize(displacement)
    )

D = np.asarray(displacements)

splitter = KFold(
    n_splits=FOLDS,
    shuffle=True,
    random_state=SEED,
)

scores = np.zeros(len(D))

for train, test in splitter.split(D):

    direction = normalize(
        D[train].mean(axis=0)
    )

    scores[test] = D[test] @ direction

# Randomly reverse recording directions, refitting
# the shared direction separately for every fold.

splits = list(splitter.split(D))

null_scores = []

for _ in range(2000):

    signs = rng.choice(
        [-1.0, 1.0], size=len(D)
    )

    randomized = D * signs[:, None]

    trial_scores = np.zeros(len(D))

    for train, test in splits:

        direction = normalize(
            randomized[train].mean(axis=0)
        )

        trial_scores[test] = (
            randomized[test] @ direction
        )

    null_scores.append(
        trial_scores.mean()
    )

null_scores = np.asarray(null_scores)

observed = float(scores.mean())

p = float(
    (
        1 + np.count_nonzero(
            null_scores >= observed - 1e-12
        )
    )
    / (len(null_scores) + 1)
)

summary = {
    "eligible_recordings": len(D),
    "boundary_window_segments": WINDOW,
    "cross_validation_folds": FOLDS,
    "mean_heldout_directional_alignment": observed,
    "median_heldout_directional_alignment": float(
        np.median(scores)
    ),
    "positive_alignment_fraction": float(
        np.mean(scores > 0)
    ),
    "random_reversal_null_mean": float(
        null_scores.mean()
    ),
    "random_reversal_null_std": float(
        null_scores.std(ddof=1)
    ),
    "permutation_p": p,
}

(
    DEST / "results/directional-progression-summary.json"
).write_text(
    json.dumps(summary, indent=2) + "\n"
)

with (
    DEST / "results/directional-progression.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.writer(
        f,
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writerow([
        "recording_id",
        "heldout_directional_alignment",
    ])

    writer.writerows(zip(ids, scores))

print(json.dumps(summary, indent=2))
