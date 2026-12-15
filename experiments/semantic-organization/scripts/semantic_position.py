#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
from scipy.stats import spearmanr, kendalltau
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

SEED = 42
FOLDS = 5
MIN_SEGMENTS = 14
ALPHA = 1.0
TRIMS = (0, 1, 2, 3, 4)

with (
    DEST / "inventories/embedding-segments.tsv"
).open(encoding="utf-8") as f:
    segments = list(csv.DictReader(f, delimiter="\t"))

vectors = np.load(
    DEST / "embeddings/segment-embeddings.npy"
).astype(np.float64)

vectors /= np.linalg.norm(
    vectors, axis=1, keepdims=True
)

groups = defaultdict(list)

for row in segments:
    groups[row["recording_id"]].append(row)

recordings = {}

for rid, group in sorted(groups.items()):

    group.sort(
        key=lambda r: int(r["segment_index"])
    )

    if len(group) < MIN_SEGMENTS:
        continue

    recordings[rid] = vectors[
        [int(r["embedding_index"]) for r in group]
    ]

ids = list(recordings)

splits = list(
    KFold(
        n_splits=FOLDS,
        shuffle=True,
        random_state=SEED,
    ).split(ids)
)

def prepare(trim, centered):

    features = []
    positions = []

    for rid in ids:

        X = recordings[rid].copy()

        if trim:
            X = X[trim:-trim]

        if centered:
            X -= X.mean(axis=0, keepdims=True)

        y = np.linspace(0, 1, len(X))

        features.append(X)
        positions.append(y)

    return features, positions

def fit_predict(features, positions):

    predictions = [None] * len(ids)

    for train, test in splits:

        X_train = np.concatenate([
            features[i] for i in train
        ])

        y_train = np.concatenate([
            positions[i] for i in train
        ])

        # Give each recording equal total weight.

        weights = np.concatenate([
            np.full(
                len(features[i]),
                1.0 / len(features[i])
            )
            for i in train
        ])

        weights /= weights.mean()

        model = Ridge(alpha=ALPHA)

        model.fit(
            X_train,
            y_train,
            sample_weight=weights,
        )

        for i in test:
            predictions[i] = model.predict(features[i])

    return predictions

def evaluate(predictions, positions):

    rows = []

    for rid, predicted, actual in zip(
        ids, predictions, positions
    ):

        rho = spearmanr(
            predicted, actual
        ).statistic

        tau = kendalltau(
            predicted, actual
        ).statistic

        i, j = np.triu_indices(
            len(actual), k=1
        )

        differences = predicted[j] - predicted[i]

        pair_accuracy = (
            np.mean(differences > 0)
            + 0.5 * np.mean(differences == 0)
        )

        rows.append({
            "recording_id": rid,
            "segment_count": len(actual),
            "spearman_rho": float(rho),
            "kendall_tau": float(tau),
            "pairwise_order_accuracy": float(
                pair_accuracy
            ),
            "mean_absolute_error": float(
                np.abs(predicted - actual).mean()
            ),
            "baseline_absolute_error": float(
                np.abs(actual - 0.5).mean()
            ),
        })

    return rows

summaries = []
all_rows = []
all_predictions = []

for centered in (False, True):

    for trim in TRIMS:

        features, positions = prepare(
            trim, centered
        )

        predictions = fit_predict(
            features, positions
        )

        rows = evaluate(
            predictions, positions
        )

        mode = (
            "recording-centered"
            if centered
            else "absolute"
        )

        summary = {
            "representation": mode,
            "trim_segments": trim,
            "recordings": len(ids),
            "segments": sum(map(len, features)),
            "ridge_alpha": ALPHA,
        }

        for field in (
            "spearman_rho",
            "kendall_tau",
            "pairwise_order_accuracy",
            "mean_absolute_error",
            "baseline_absolute_error",
        ):

            values = np.asarray([
                r[field] for r in rows
            ])

            summary["mean_" + field] = float(
                np.nanmean(values)
            )

            summary["median_" + field] = float(
                np.nanmedian(values)
            )

        summaries.append(summary)

        for row in rows:

            row["representation"] = mode
            row["trim_segments"] = trim

            all_rows.append(row)

        for rid, predicted, actual in zip(
            ids, predictions, positions
        ):

            for j, (p, a) in enumerate(
                zip(predicted, actual)
            ):

                all_predictions.append({
                    "recording_id": rid,
                    "representation": mode,
                    "trim_segments": trim,
                    "segment_index": j + trim,
                    "actual_position": float(a),
                    "predicted_position": float(p),
                })

        print(
            json.dumps(summary, indent=2),
            flush=True,
        )

def write_tsv(path, rows):

    with path.open(
        "w", encoding="utf-8", newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0]),
            delimiter="\t",
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerows(rows)

write_tsv(
    DEST / "results/semantic-position-recordings.tsv",
    all_rows,
)

write_tsv(
    DEST / "results/semantic-position-predictions.tsv",
    all_predictions,
)

write_tsv(
    DEST / "results/semantic-position-summary.tsv",
    summaries,
)

(
    DEST / "results/semantic-position-summary.json"
).write_text(
    json.dumps(summaries, indent=2) + "\n"
)
