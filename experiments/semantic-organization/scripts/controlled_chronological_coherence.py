#!/usr/bin/env python3

import csv
import json
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

rng = np.random.default_rng(42)

def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

population = {
    r["recording_id"]: r
    for r in read_tsv(
        DEST / "inventories/population.tsv"
    )
}

rows = read_tsv(
    DEST / "results/lexical-sequential-all-words.tsv"
)

rows = [
    r for r in rows
    if r["population"] == "primary"
]

dates = [
    datetime.fromisoformat(r["chronology_time"])
    for r in rows
]

origin = min(dates)

time = np.asarray([
    (d - origin).total_seconds() / 86400 / 30.4375
    for d in dates
])

length = np.log(np.asarray([
    int(r["segment_count"])
    for r in rows
], dtype=float))

lexical = np.asarray([
    float(r["lexical_coherence_excess"])
    for r in rows
])

neural = np.asarray([
    float(r["neural_coherence_excess"])
    for r in rows
])

filesystem = np.asarray([
    population[r["recording_id"]]["chronology_source"]
    == "filesystem"
    for r in rows
], dtype=float)

ones = np.ones(len(rows))

models = [
    (
        "chronology-only",
        ["intercept", "elapsed_months"],
        np.column_stack([ones, time]),
    ),
    (
        "length-controlled",
        ["intercept", "elapsed_months", "log_segments"],
        np.column_stack([ones, time, length]),
    ),
    (
        "lexical-and-length-controlled",
        [
            "intercept",
            "elapsed_months",
            "log_segments",
            "lexical_excess",
        ],
        np.column_stack([
            ones, time, length, lexical
        ]),
    ),
    (
        "provenance-controlled",
        [
            "intercept",
            "elapsed_months",
            "log_segments",
            "lexical_excess",
            "filesystem_timestamp",
        ],
        np.column_stack([
            ones, time, length, lexical, filesystem
        ]),
    ),
]

results = []

for name, fields, X in models:

    beta = np.linalg.lstsq(
        X, neural, rcond=None
    )[0]

    fitted = X @ beta
    residual = neural - fitted

    r_squared = 1 - (
        np.sum(residual ** 2)
        / np.sum((neural - neural.mean()) ** 2)
    )

    bootstrap = []

    for _ in range(3000):

        indices = rng.integers(
            0, len(rows), size=len(rows)
        )

        Xb = X[indices]

        if np.linalg.matrix_rank(Xb) < X.shape[1]:
            continue

        bootstrap.append(
            np.linalg.lstsq(
                Xb,
                neural[indices],
                rcond=None,
            )[0]
        )

    intervals = np.quantile(
        np.asarray(bootstrap),
        [0.025, 0.975],
        axis=0,
    )

    result = {
        "model": name,
        "recordings": len(rows),
        "r_squared": float(r_squared),
        "bootstrap_replicates": len(bootstrap),
        "coefficients": {
            field: {
                "estimate": float(beta[i]),
                "lower_95": float(intervals[0, i]),
                "upper_95": float(intervals[1, i]),
            }
            for i, field in enumerate(fields)
        },
    }

    results.append(result)

    print(json.dumps(result, indent=2))

(
    DEST / "results/controlled-chronological-coherence.json"
).write_text(
    json.dumps(results, indent=2) + "\n"
)
