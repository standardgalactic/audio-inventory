#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (
    DEST / "results/semantic-lag-profile.tsv"
).open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

profiles = defaultdict(dict)

for row in rows:

    rid = row["recording_id"]
    lag = int(row["lag"])

    profiles[rid][lag] = (
        float(row["similarity_excess"]),
        int(row["pair_count"]),
    )

results = []

for maximum_lag in (4, 8, 12, 16, 20):

    eligible = [
        rid for rid, profile in profiles.items()
        if all(
            lag in profile
            for lag in range(1, maximum_lag + 1)
        )
    ]

    print()
    print(
        f"FIXED POPULATION: {len(eligible)} recordings "
        f"through lag {maximum_lag}"
    )

    print("Lag\tMean excess\tMedian excess")

    for lag in range(1, maximum_lag + 1):

        values = np.asarray([
            profiles[rid][lag][0]
            for rid in eligible
        ])

        results.append({
            "maximum_lag": maximum_lag,
            "recordings": len(eligible),
            "lag": lag,
            "mean_excess": float(values.mean()),
            "median_excess": float(np.median(values)),
            "standard_deviation": float(
                values.std(ddof=1)
            ),
        })

        print(
            f"{lag}\t"
            f"{values.mean():+.6f}\t"
            f"{np.median(values):+.6f}"
        )

with (
    DEST / "results/controlled-semantic-lag-profiles.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)

