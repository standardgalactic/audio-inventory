#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

PERMUTATIONS = 2000
MIN_SEGMENTS = 4
SEED = 42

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

for segment in segments:
    groups[segment["recording_id"]].append(segment)

results = []
lag_results = []
excluded = []

for record in records:

    rid = record["recording_id"]

    group = sorted(
        groups[rid],
        key=lambda r: int(r["segment_index"])
    )

    indices = [
        int(r["embedding_index"])
        for r in group
    ]

    X = vectors[indices]
    n = len(X)

    assert n == int(record["segment_count"])

    assert [
        int(r["segment_index"]) for r in group
    ] == list(range(n))

    if n < MIN_SEGMENTS:
        excluded.append(rid)
        continue

    S = np.clip(X @ X.T, -1.0, 1.0)

    observed = float(
        np.diag(S, k=1).mean()
    )

    summed = X.sum(axis=0)

    expected = float(
        (summed @ summed - n)
        / (n * (n - 1))
    )

    excess = observed - expected

    permutations = np.argsort(
        rng.random((PERMUTATIONS, n)),
        axis=1,
    )

    randomized = S[
        permutations[:, :-1],
        permutations[:, 1:],
    ].mean(axis=1)

    null_mean = float(randomized.mean())
    null_std = float(randomized.std(ddof=1))

    z = (
        (observed - expected) / null_std
        if null_std > 1e-12
        else None
    )

    p = float(
        (1 + np.count_nonzero(
            randomized >= observed
        ))
        / (PERMUTATIONS + 1)
    )

    results.append({
        "recording_id": rid,
        "title": record["title"],
        "population": record["population"],
        "chronology_time": record["chronology_time"],
        "segment_count": n,
        "observed_coherence": observed,
        "expected_random_coherence": expected,
        "sequential_coherence_excess": excess,
        "simulated_null_mean": null_mean,
        "simulated_null_std": null_std,
        "z_score": z,
        "permutation_p": p,
    })

    for lag in range(1, n):

        similarity = float(
            np.diag(S, k=lag).mean()
        )

        lag_results.append({
            "recording_id": rid,
            "lag": lag,
            "pair_count": n - lag,
            "mean_similarity": similarity,
            "random_pair_similarity": expected,
            "similarity_excess": similarity - expected,
        })

# Benjamini-Hochberg correction

pvalues = np.asarray([
    r["permutation_p"] for r in results
])

order = np.argsort(pvalues)
m = len(pvalues)

adjusted = (
    pvalues[order] * m
    / np.arange(1, m + 1)
)

adjusted = np.minimum.accumulate(
    adjusted[::-1]
)[::-1]

adjusted = np.minimum(adjusted, 1.0)

qvalues = np.empty(m)
qvalues[order] = adjusted

for row, q in zip(results, qvalues):
    row["fdr_q"] = float(q)

write_tsv(
    DEST / "results/sequential-coherence.tsv",
    results,
)

write_tsv(
    DEST / "results/semantic-lag-profile.tsv",
    lag_results,
)

excesses = np.asarray([
    r["sequential_coherence_excess"]
    for r in results
])

# Recording-level bootstrap confidence interval

bootstrap = np.empty(5000)

for i in range(len(bootstrap)):
    bootstrap[i] = rng.choice(
        excesses,
        size=len(excesses),
        replace=True,
    ).mean()

summary = {
    "total_recordings": len(records),
    "eligible_recordings": len(results),
    "excluded_short_recordings": len(excluded),
    "minimum_segments": MIN_SEGMENTS,
    "permutations_per_recording": PERMUTATIONS,
    "random_seed": SEED,
    "mean_observed_coherence": float(np.mean([
        r["observed_coherence"] for r in results
    ])),
    "mean_expected_random_coherence": float(np.mean([
        r["expected_random_coherence"]
        for r in results
    ])),
    "mean_coherence_excess": float(excesses.mean()),
    "median_coherence_excess": float(
        np.median(excesses)
    ),
    "bootstrap_95_percent_interval": (
        np.quantile(
            bootstrap, [0.025, 0.975]
        ).tolist()
    ),
    "positive_excess_recordings": int(
        np.count_nonzero(excesses > 0)
    ),
    "positive_excess_fraction": float(
        np.mean(excesses > 0)
    ),
    "significant_uncorrected": int(
        np.count_nonzero(pvalues < 0.05)
    ),
    "significant_fdr_corrected": int(
        np.count_nonzero(qvalues < 0.05)
    ),
}

(DEST / "results/sequential-coherence-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

print(json.dumps(summary, indent=2))

print("\nHIGHEST SEQUENTIAL COHERENCE EXCESS")

for r in sorted(
    results,
    key=lambda r: r["sequential_coherence_excess"],
    reverse=True,
)[:15]:
    print(
        f"{r['sequential_coherence_excess']:+.6f} "
        f"{r['title']}"
    )

print("\nLOWEST SEQUENTIAL COHERENCE EXCESS")

for r in sorted(
    results,
    key=lambda r: r["sequential_coherence_excess"],
)[:15]:
    print(
        f"{r['sequential_coherence_excess']:+.6f} "
        f"{r['title']}"
    )
