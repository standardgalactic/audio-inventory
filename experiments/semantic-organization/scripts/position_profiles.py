#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (
    DEST / "results/semantic-position-predictions.tsv"
).open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)

for row in rows:

    key = (
        row["representation"],
        int(row["trim_segments"]),
        row["recording_id"],
    )

    groups[key].append((
        float(row["actual_position"]),
        float(row["predicted_position"]),
    ))

grid = np.linspace(0, 1, 21)

profiles = defaultdict(list)

for (mode, trim, rid), pairs in groups.items():

    pairs.sort()

    actual, predicted = np.asarray(pairs).T

    profiles[(mode, trim)].append(
        np.interp(grid, actual, predicted)
    )

results = []

for (mode, trim), curves in sorted(
    profiles.items()
):

    curves = np.asarray(curves)

    mean = curves.mean(axis=0)
    median = np.median(curves, axis=0)

    lower, upper = np.quantile(
        curves, [0.25, 0.75], axis=0
    )

    print(f"\n{mode}, trim={trim}")
    print("Position\tMean\tMedian")

    for j, position in enumerate(grid):

        results.append({
            "representation": mode,
            "trim_segments": trim,
            "recordings": len(curves),
            "normalized_position": float(position),
            "mean_prediction": float(mean[j]),
            "median_prediction": float(median[j]),
            "lower_quartile": float(lower[j]),
            "upper_quartile": float(upper[j]),
        })

        print(
            f"{position:.2f}\t"
            f"{mean[j]:+.6f}\t"
            f"{median[j]:+.6f}"
        )

with (
    DEST / "results/semantic-position-profiles.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)
