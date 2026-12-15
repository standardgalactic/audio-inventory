#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

SEED = 42
PERMUTATIONS = 2000
BLOCK_SIZES = (1, 2, 3, 4, 6)
MIN_BLOCKS = 4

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

def fdr_correct(pvalues):
    pvalues = np.asarray(pvalues)
    order = np.argsort(pvalues)
    m = len(pvalues)

    adjusted = (
        pvalues[order] * m
        / np.arange(1, m + 1)
    )

    adjusted = np.minimum.accumulate(
        adjusted[::-1]
    )[::-1]

    result = np.empty(m)
    result[order] = np.minimum(adjusted, 1.0)

    return result

records = read_tsv(
    DEST / "inventories/embedding-recordings.tsv"
)

segments = read_tsv(
    DEST / "inventories/embedding-segments.tsv"
)

vectors = np.load(
    DEST / "embeddings/segment-embeddings.npy"
).astype(np.float64)

assert vectors.shape == (12850, 768)

vectors /= np.linalg.norm(
    vectors, axis=1, keepdims=True
)

groups = defaultdict(list)

for row in segments:
    groups[row["recording_id"]].append(row)

results = []
summaries = []

for block_size in BLOCK_SIZES:

    scale_results = []

    for record in records:

        rid = record["recording_id"]

        group = sorted(
            groups[rid],
            key=lambda r: int(r["segment_index"]),
        )

        X = vectors[
            [int(r["embedding_index"]) for r in group]
        ]

        n = len(X)

        blocks = [
            np.arange(start, min(start + block_size, n))
            for start in range(0, n, block_size)
        ]

        m = len(blocks)

        if m < MIN_BLOCKS:
            continue

        starts = np.asarray([
            block[0] for block in blocks
        ])

        ends = np.asarray([
            block[-1] for block in blocks
        ])

        # Directed boundary similarity:
        # end of block i to beginning of block j.

        S = X[ends] @ X[starts].T

        observed = float(
            np.diag(S, k=1).mean()
        )

        mask = ~np.eye(m, dtype=bool)

        expected = float(S[mask].mean())

        permutations = np.argsort(
            rng.random((PERMUTATIONS, m)),
            axis=1,
        )

        randomized = S[
            permutations[:, :-1],
            permutations[:, 1:],
        ].mean(axis=1)

        p = float(
            (
                1 + np.count_nonzero(
                    randomized >= observed - 1e-12
                )
            )
            / (PERMUTATIONS + 1)
        )

        scale_results.append({
            "recording_id": rid,
            "title": record["title"],
            "population": record["population"],
            "chronology_time": record["chronology_time"],
            "segment_count": n,
            "block_size": block_size,
            "block_count": m,
            "observed_boundary_coherence": observed,
            "expected_boundary_coherence": expected,
            "boundary_coherence_excess": observed - expected,
            "permutation_p": p,
        })

    if not scale_results:
        continue

    qvalues = fdr_correct([
        r["permutation_p"] for r in scale_results
    ])

    for row, q in zip(scale_results, qvalues):
        row["fdr_q"] = float(q)

    excess = np.asarray([
        r["boundary_coherence_excess"]
        for r in scale_results
    ])

    summary = {
        "block_size": block_size,
        "nominal_block_words": block_size * 512,
        "eligible_recordings": len(scale_results),
        "mean_boundary_excess": float(excess.mean()),
        "median_boundary_excess": float(np.median(excess)),
        "positive_fraction": float(np.mean(excess > 0)),
        "significant_fdr": int(np.sum(qvalues < 0.05)),
        "significant_fraction": float(np.mean(qvalues < 0.05)),
    }

    summaries.append(summary)
    results.extend(scale_results)

    print(json.dumps(summary, indent=2), flush=True)

write_tsv(
    DEST / "results/block-permutation.tsv",
    results,
)

write_tsv(
    DEST / "results/block-permutation-summary.tsv",
    summaries,
)

(
    DEST / "results/block-permutation-summary.json"
).write_text(
    json.dumps(summaries, indent=2) + "\n"
)
