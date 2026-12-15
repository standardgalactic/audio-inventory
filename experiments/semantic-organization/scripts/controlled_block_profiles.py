#!/usr/bin/env python3

import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (
    DEST / "results/block-permutation.tsv"
).open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

profiles = defaultdict(dict)

for row in rows:
    profiles[row["recording_id"]][
        int(row["block_size"])
    ] = float(row["boundary_coherence_excess"])

results = []

for maximum in (2, 3, 4, 6):

    scales = [
        b for b in (1, 2, 3, 4, 6)
        if b <= maximum
    ]

    eligible = [
        rid for rid, profile in profiles.items()
        if all(b in profile for b in scales)
    ]

    print(
        f"\nMaximum block size: {maximum}; "
        f"recordings: {len(eligible)}"
    )

    if not eligible:
        continue

    baseline = np.asarray([
        profiles[rid][1] for rid in eligible
    ])

    for scale in scales:

        values = np.asarray([
            profiles[rid][scale]
            for rid in eligible
        ])

        differences = values - baseline

        result = {
            "maximum_block_size": maximum,
            "block_size": scale,
            "recordings": len(eligible),
            "mean_excess": float(values.mean()),
            "median_excess": float(np.median(values)),
            "mean_change_from_single_segment": float(
                differences.mean()
            ),
            "positive_fraction": float(
                np.mean(values > 0)
            ),
        }

        results.append(result)

        print(
            f"{scale}\t"
            f"{values.mean():+.6f}\t"
            f"{np.median(values):+.6f}\t"
            f"{differences.mean():+.6f}"
        )

with (
    DEST / "results/controlled-block-profiles.tsv"
).open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(results)
