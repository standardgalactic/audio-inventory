#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization/results"

rng = np.random.default_rng(42)
BOOTSTRAPS = 5000

with (DEST / "sequence-reconstruction.tsv").open() as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(dict)

for row in rows:

    key = (
        int(row["trim_segments"]),
        row["method"],
        row["lambda"],
    )

    rid = row["recording_id"]

    assert rid not in groups[key]

    groups[key][rid] = row

metrics = (
    "pairwise_order_accuracy",
    "directed_adjacency_recovery",
    "undirected_adjacency_recovery",
    "normalized_displacement_error",
)

results = []

for trim in (0, 2, 4):

    baseline = groups[(trim, "positional-sort", "")]
    ids = sorted(baseline)

    indices = rng.integers(
        0, len(ids),
        size=(BOOTSTRAPS, len(ids)),
    )

    for (t, method, weight), group in groups.items():

        if t != trim or method == "positional-sort":
            continue

        assert set(group) == set(baseline)

        for metric in metrics:

            differences = np.asarray([
                float(group[rid][metric])
                - float(baseline[rid][metric])
                for rid in ids
            ])

            # Lower displacement error is better.
            if metric == "normalized_displacement_error":
                differences *= -1

            bootstrap = differences[indices].mean(axis=1)

            lower, upper = np.quantile(
                bootstrap, [0.025, 0.975]
            )

            result = {
                "trim_segments": trim,
                "method": method,
                "lambda": weight,
                "metric": metric,
                "recordings": len(ids),
                "mean_improvement": float(differences.mean()),
                "median_improvement": float(np.median(differences)),
                "lower_95": float(lower),
                "upper_95": float(upper),
                "improved_fraction": float(
                    np.mean(differences > 0)
                ),
                "unchanged_fraction": float(
                    np.mean(differences == 0)
                ),
                "worsened_fraction": float(
                    np.mean(differences < 0)
                ),
            }

            results.append(result)

            if metric in (
                "pairwise_order_accuracy",
                "directed_adjacency_recovery",
            ):

                print(
                    f"trim={trim} "
                    f"{method:20s} "
                    f"{weight:>5s} "
                    f"{metric:30s} "
                    f"{differences.mean():+.5f} "
                    f"[{lower:+.5f}, {upper:+.5f}]"
                )

with (DEST / "reconstruction-comparison.tsv").open(
    "w", newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)
