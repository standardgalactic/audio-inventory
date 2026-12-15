#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

SEED = 42
TRIMS = (0, 2, 4)
LAMBDAS = (0.0, 0.1, 0.3, 1.0, 3.0, 10.0)

rng = np.random.default_rng(SEED)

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

segments = read_tsv(
    DEST / "inventories/embedding-segments.tsv"
)

predictions = read_tsv(
    DEST / "results/semantic-position-predictions.tsv"
)

vectors = np.load(
    DEST / "embeddings/segment-embeddings.npy"
).astype(np.float64)

vectors /= np.linalg.norm(
    vectors, axis=1, keepdims=True
)

lookup = {
    (r["recording_id"], int(r["segment_index"])):
        int(r["embedding_index"])
    for r in segments
}

groups = defaultdict(list)

for row in predictions:

    if row["representation"] != "recording-centered":
        continue

    trim = int(row["trim_segments"])

    if trim not in TRIMS:
        continue

    groups[(trim, row["recording_id"])].append(row)

def objective(order, distances, positions, weight):

    continuity = distances[
        order[:-1], order[1:]
    ].mean()

    target = np.linspace(0, 1, len(order))

    positional = np.mean(
        (positions[order] - target) ** 2
    )

    return float(
        continuity + weight * positional
    )

def greedy_path(distances, start):

    n = len(distances)

    available = np.ones(n, dtype=bool)
    available[start] = False

    order = [start]

    while len(order) < n:

        candidates = np.flatnonzero(available)

        nxt = candidates[
            np.argmin(
                distances[order[-1], candidates]
            )
        ]

        order.append(nxt)
        available[nxt] = False

    return np.asarray(order)

def optimize(order, distances, positions, weight):

    order = order.copy()

    best = objective(
        order, distances, positions, weight
    )

    n = len(order)

    for _ in range(30):

        improved = False

        for i in range(n - 1):

            for j in range(i + 1, n):

                candidate = order.copy()

                candidate[i:j + 1] = (
                    candidate[i:j + 1][::-1]
                )

                value = objective(
                    candidate,
                    distances,
                    positions,
                    weight,
                )

                if value < best - 1e-10:

                    order = candidate
                    best = value
                    improved = True

        if not improved:
            break

    return order, best

def evaluate(order, truth):

    # Original positions are used only for evaluation.

    recovered = truth[order]

    n = len(recovered)

    i, j = np.triu_indices(n, k=1)

    accuracy = np.mean(
        recovered[i] < recovered[j]
    )

    adjacent = np.diff(recovered)

    return {
        "pairwise_order_accuracy": float(accuracy),
        "orientation_free_accuracy": float(
            max(accuracy, 1 - accuracy)
        ),
        "directed_adjacency_recovery": float(
            np.mean(adjacent == 1)
        ),
        "undirected_adjacency_recovery": float(
            np.mean(np.abs(adjacent) == 1)
        ),
        "normalized_displacement_error": float(
            np.abs(
                recovered - np.arange(n)
            ).mean() / (n - 1)
        ),
        "exact_reconstruction": int(
            np.array_equal(
                recovered, np.arange(n)
            )
        ),
    }

results = []

for (trim, rid), rows in sorted(groups.items()):

    rows.sort(
        key=lambda r: int(r["segment_index"])
    )

    n = len(rows)

    indices = [
        lookup[
            (rid, int(r["segment_index"]))
        ]
        for r in rows
    ]

    X = vectors[indices]

    positions = np.asarray([
        float(r["predicted_position"])
        for r in rows
    ])

    # Deliberately erase the original input ordering.

    shuffle = rng.permutation(n)

    X = X[shuffle]
    positions = positions[shuffle]

    truth = shuffle.copy()

    distances = np.clip(
        1 - X @ X.T, 0, 2
    )

    positional_order = np.argsort(
        positions, kind="stable"
    )

    def register(method, weight, order):

        results.append({
            "recording_id": rid,
            "trim_segments": trim,
            "segment_count": n,
            "method": method,
            "lambda": weight,
            **evaluate(order, truth),
        })

    register(
        "random",
        "",
        rng.permutation(n),
    )

    register(
        "positional-sort",
        "",
        positional_order,
    )

    # Pure semantic initializations use no position
    # predictions or original sequence information.

    semantic_starts = [
        greedy_path(distances, start)
        for start in range(n)
    ]

    candidates = [
        optimize(
            order, distances, positions, 0.0
        )
        for order in semantic_starts
    ]

    semantic_order, _ = min(
        candidates,
        key=lambda item: item[1],
    )

    register(
        "semantic-only",
        0.0,
        semantic_order,
    )

    # Orient the semantic path using predicted position.

    oriented = semantic_order.copy()

    if objective(
        oriented[::-1],
        distances,
        positions,
        1.0,
    ) < objective(
        oriented,
        distances,
        positions,
        1.0,
    ):
        oriented = oriented[::-1]

    register(
        "semantic-oriented",
        "",
        oriented,
    )

    for weight in LAMBDAS:

        if weight == 0:
            continue

        starts = [
            positional_order,
            oriented,
            oriented[::-1],
        ]

        candidates = [
            optimize(
                order,
                distances,
                positions,
                weight,
            )
            for order in starts
        ]

        best, _ = min(
            candidates,
            key=lambda item: item[1],
        )

        register(
            "hybrid",
            weight,
            best,
        )

    if len(results) % 900 == 0:
        print(
            "Completed evaluations:",
            len(results),
            flush=True,
        )

write_tsv(
    DEST / "results/sequence-reconstruction.tsv",
    results,
)

aggregated = defaultdict(list)

for row in results:

    key = (
        row["trim_segments"],
        row["method"],
        row["lambda"],
    )

    aggregated[key].append(row)

summaries = []

for (trim, method, weight), rows in aggregated.items():

    summary = {
        "trim_segments": trim,
        "method": method,
        "lambda": weight,
        "recordings": len(rows),
    }

    for field in (
        "pairwise_order_accuracy",
        "orientation_free_accuracy",
        "directed_adjacency_recovery",
        "undirected_adjacency_recovery",
        "normalized_displacement_error",
        "exact_reconstruction",
    ):

        summary["mean_" + field] = float(
            np.mean([
                r[field] for r in rows
            ])
        )

    summaries.append(summary)

    print(json.dumps(summary), flush=True)

write_tsv(
    DEST / "results/sequence-reconstruction-summary.tsv",
    summaries,
)

(
    DEST / "results/sequence-reconstruction-summary.json"
).write_text(
    json.dumps(summaries, indent=2) + "\n"
)
