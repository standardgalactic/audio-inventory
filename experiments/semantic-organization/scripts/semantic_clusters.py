#!/usr/bin/env python3

import csv
import json
from pathlib import Path

import numpy as np

from sklearn.cluster import KMeans
from sklearn.metrics import (
    silhouette_score,
    adjusted_rand_score,
    adjusted_mutual_info_score,
    normalized_mutual_info_score,
)
from sklearn.metrics.cluster import contingency_matrix

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

RESOLUTIONS = (8, 12, 16, 24, 32)
SEED = 42

def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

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

records = read_tsv(
    DEST / "inventories/embedding-recordings.tsv"
)

population = read_tsv(
    DEST / "inventories/population.tsv"
)

matrix = np.load(
    DEST / "embeddings/recording-centroids.npy"
)

ids = [r["recording_id"] for r in records]

assert len(ids) == len(set(ids)) == 850
assert ids == [
    r["recording_id"] for r in population
]
assert matrix.shape == (850, 768)
assert np.isfinite(matrix).all()
assert np.allclose(
    np.linalg.norm(matrix, axis=1),
    1,
    atol=1e-5,
)

summary = []

for k in RESOLUTIONS:

    print(f"\nFITTING K-MEANS: k={k}", flush=True)

    model = KMeans(
        n_clusters=k,
        n_init=20,
        random_state=SEED,
        max_iter=500,
    )

    labels = model.fit_predict(matrix)

    assert len(set(labels)) == k

    silhouette = silhouette_score(
        matrix,
        labels,
        metric="cosine",
    )

    sizes = np.bincount(labels, minlength=k)
    proportions = sizes / len(records)

    entropy = float(
        -np.sum(proportions * np.log(proportions))
    )

    normalized_entropy = entropy / np.log(k)

    centers = model.cluster_centers_.copy()

    centers /= np.linalg.norm(
        centers, axis=1, keepdims=True
    )

    similarities = np.sum(
        matrix * centers[labels],
        axis=1,
    )

    clusters = []

    for cluster in range(k):

        indices = np.flatnonzero(
            labels == cluster
        )

        ordered = indices[
            np.argsort(
                similarities[indices]
            )[::-1]
        ]

        clusters.append({
            "cluster": cluster,
            "size": int(len(indices)),
            "mean_centroid_similarity": float(
                similarities[indices].mean()
            ),
            "representatives": [
                {
                    "recording_id": ids[i],
                    "title": records[i]["title"],
                    "centroid_similarity": float(
                        similarities[i]
                    ),
                }
                for i in ordered[:10]
            ],
        })

    clusters.sort(
        key=lambda c: c["size"],
        reverse=True,
    )

    lexical_rows = read_tsv(
        DEST / "classifications"
        / f"lexical-topic-weights-{k}.tsv"
    )

    lexical = {
        r["recording_id"]: int(
            r["dominant_topic"]
        )
        for r in lexical_rows
    }

    assert len(lexical_rows) == 850
    assert set(lexical) == set(ids)

    lexical_labels = np.asarray([
        lexical[rid] for rid in ids
    ])

    ari = adjusted_rand_score(
        lexical_labels, labels
    )

    ami = adjusted_mutual_info_score(
        lexical_labels, labels
    )

    nmi = normalized_mutual_info_score(
        lexical_labels, labels
    )

    contingency = contingency_matrix(
        lexical_labels, labels
    )

    result = {
        "method": "euclidean-kmeans-normalized-centroids",
        "evaluation_metric": "cosine",
        "recording_count": len(records),
        "cluster_count": k,
        "random_seed": SEED,
        "n_init": 20,
        "iterations": int(model.n_iter_),
        "inertia": float(model.inertia_),
        "silhouette_score": float(silhouette),
        "normalized_cluster_entropy": float(
            normalized_entropy
        ),
        "lexical_adjusted_rand_index": float(ari),
        "lexical_adjusted_mutual_information": float(ami),
        "lexical_normalized_mutual_information": float(nmi),
        "contingency": {
            "lexical_topics": np.unique(
                lexical_labels
            ).tolist(),
            "semantic_clusters": np.unique(
                labels
            ).tolist(),
            "counts": contingency.tolist(),
        },
        "clusters": clusters,
    }

    output = (
        DEST / "results"
        / f"semantic-clusters-{k}.json"
    )

    output.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    write_tsv(
        DEST / "classifications"
        / f"semantic-clusters-{k}.tsv",
        [
            {
                "recording_id": rid,
                "semantic_cluster": int(labels[i]),
                "lexical_topic": int(lexical_labels[i]),
                "centroid_similarity": float(
                    similarities[i]
                ),
            }
            for i, rid in enumerate(ids)
        ],
    )

    summary.append({
        "clusters": k,
        "silhouette": float(silhouette),
        "adjusted_rand_index": float(ari),
        "adjusted_mutual_information": float(ami),
        "normalized_mutual_information": float(nmi),
        "normalized_cluster_entropy": float(
            normalized_entropy
        ),
        "smallest_cluster": int(sizes.min()),
        "largest_cluster": int(sizes.max()),
        "inertia": float(model.inertia_),
    })

    print(
        f"Silhouette: {silhouette:.6f}\n"
        f"ARI:        {ari:.6f}\n"
        f"AMI:        {ami:.6f}\n"
        f"NMI:        {nmi:.6f}\n"
        f"Entropy:    {normalized_entropy:.6f}",
        flush=True,
    )

    print("\nCLUSTER REPRESENTATIVES")

    for c in clusters:
        print(
            f"{c['cluster']:2d} "
            f"({c['size']:3d}) "
            f"{c['mean_centroid_similarity']:.4f} "
            f"{c['representatives'][0]['title']}"
        )

    write_tsv(
        DEST / "results/semantic-clustering-summary.tsv",
        summary,
    )

print("\nAll clustering resolutions completed.")
