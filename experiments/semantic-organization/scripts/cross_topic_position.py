#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

clusters = {
    r["recording_id"]: int(r["semantic_cluster"])
    for r in read_tsv(
        DEST / "classifications/semantic-clusters-12.tsv"
    )
}

segments = read_tsv(
    DEST / "inventories/embedding-segments.tsv"
)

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

    if len(group) < 14:
        continue

    group.sort(
        key=lambda r: int(r["segment_index"])
    )

    recordings[rid] = vectors[
        [int(r["embedding_index"]) for r in group]
    ]

results = []
summaries = []

for trim in (0, 2, 4):

    X = {}
    y = {}

    for rid, values in recordings.items():

        values = values.copy()

        if trim:
            values = values[trim:-trim]

        values -= values.mean(
            axis=0, keepdims=True
        )

        X[rid] = values
        y[rid] = np.linspace(0, 1, len(values))

    trim_results = []

    for cluster in sorted(set(clusters.values())):

        train = [
            rid for rid in X
            if clusters[rid] != cluster
        ]

        test = [
            rid for rid in X
            if clusters[rid] == cluster
        ]

        if not test:
            continue

        features = np.concatenate([
            X[rid] for rid in train
        ])

        positions = np.concatenate([
            y[rid] for rid in train
        ])

        weights = np.concatenate([
            np.full(
                len(X[rid]),
                1.0 / len(X[rid])
            )
            for rid in train
        ])

        weights /= weights.mean()

        model = Ridge(alpha=1.0)

        model.fit(
            features,
            positions,
            sample_weight=weights,
        )

        cluster_results = []

        for rid in test:

            prediction = model.predict(X[rid])

            rho = spearmanr(
                prediction, y[rid]
            ).statistic

            i, j = np.triu_indices(
                len(prediction), k=1
            )

            differences = prediction[j] - prediction[i]

            accuracy = (
                np.mean(differences > 0)
                + 0.5 * np.mean(differences == 0)
            )

            cluster_results.append({
                "recording_id": rid,
                "heldout_cluster": cluster,
                "trim_segments": trim,
                "spearman_rho": float(rho),
                "pairwise_order_accuracy": float(
                    accuracy
                ),
            })

        trim_results.extend(cluster_results)

        print(
            f"Trim={trim} "
            f"cluster={cluster} "
            f"n={len(test)} "
            f"accuracy={np.mean([r['pairwise_order_accuracy'] for r in cluster_results]):.6f}",
            flush=True,
        )

    summary = {
        "trim_segments": trim,
        "recordings": len(trim_results),
        "mean_spearman_rho": float(
            np.nanmean([
                r["spearman_rho"]
                for r in trim_results
            ])
        ),
        "mean_pairwise_order_accuracy": float(
            np.mean([
                r["pairwise_order_accuracy"]
                for r in trim_results
            ])
        ),
    }

    summaries.append(summary)
    results.extend(trim_results)

    print(json.dumps(summary, indent=2))

with (
    DEST / "results/cross-topic-position.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)

(
    DEST / "results/cross-topic-position-summary.json"
).write_text(
    json.dumps(summaries, indent=2) + "\n"
)
