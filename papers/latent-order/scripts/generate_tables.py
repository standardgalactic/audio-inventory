#!/usr/bin/env python3

import json
import csv
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
ROOT = PAPER.parents[1]

RESULTS = ROOT / "experiments/semantic-organization/results"
TABLES = PAPER / "tables"

TABLES.mkdir(parents=True, exist_ok=True)


def load_json(filename):
    return json.loads(
        (RESULTS / filename).read_text(encoding="utf-8")
    )


def write_table(
    filename,
    caption,
    label,
    alignment,
    headers,
    rows,
    small=False,
):
    lines = [
        r"\begin{table}[H]",
        r"\centering",
        rf"\caption{{{caption}}}",
        rf"\label{{{label}}}",
    ]

    if small:
        lines.append(r"\small")

    lines.extend([
        rf"\begin{{tabular}}{{{alignment}}}",
        r"\toprule",
        " & ".join(headers) + r" \\",
        r"\midrule",
    ])

    for row in rows:
        lines.append(
            " & ".join(map(str, row)) + r" \\"
        )

    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ])

    path = TABLES / filename

    path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(f"Generated {path.relative_to(PAPER)}")


def global_semantic_organization():

    rows = []

    for k in (8, 12, 16, 24, 32):

        data = load_json(
            f"semantic-clusters-{k}.json"
        )

        sizes = [
            int(cluster["size"])
            for cluster in data["clusters"]
        ]

        assert sum(sizes) == 839
        assert len(sizes) == k

        rows.append([
            k,
            f"{data['silhouette_score']:.4f}",
            f"{data['lexical_adjusted_rand_index']:.4f}",
            f"{data['lexical_adjusted_mutual_information']:.4f}",
            f"{data['lexical_normalized_mutual_information']:.4f}",
            f"{data['normalized_cluster_entropy']:.4f}",
            f"{min(sizes)}--{max(sizes)}",
        ])

    write_table(
        filename="global-semantic-organization.tex",
        caption=(
            "Global semantic clustering and agreement "
            "with dominant lexical components across "
            "five classification resolutions. "
            "ARI denotes adjusted Rand index; "
            "AMI, adjusted mutual information; "
            "NMI, normalized mutual information; "
            "and entropy, normalized partition entropy."
        ),
        label="tab:global-semantic-organization",
        alignment="rrrrrrr",
        headers=[
            r"$K$",
            "Silhouette",
            "ARI",
            "AMI",
            "NMI",
            "Entropy",
            "Size range",
        ],
        rows=rows,
        small=True,
    )


def main():
    global_semantic_organization()



def load_tsv(filename):
    with (RESULTS / filename).open(
        encoding="utf-8", newline=""
    ) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def semantic_lag_profile():

    from collections import defaultdict
    from statistics import mean

    data = load_tsv("semantic-lag-profile.tsv")

    groups = defaultdict(list)

    for row in data:
        groups[int(row["lag"])].append(
            float(row["similarity_excess"])
        )

    rows = []

    for lag in sorted(groups):

        if lag > 12:
            continue

        values = groups[lag]

        rows.append([
            lag,
            len(values),
            f"{mean(values):+.6f}",
        ])

    write_table(
        filename="semantic-lag-profile.tex",
        caption=(
            "Mean recording-level semantic similarity "
            "excess by segment separation. Eligibility "
            "varies across separations. The table "
            "reports the first twelve separations."
        ),
        label="tab:semantic-lag-profile",
        alignment="rrr",
        headers=[
            "Separation",
            "Recordings",
            "Mean excess",
        ],
        rows=rows,
    )


def controlled_block_profiles():

    data = load_tsv("controlled-block-profiles.tsv")

    groups = {}

    for row in data:

        maximum = int(row["maximum_block_size"])
        block = int(row["block_size"])

        group = groups.setdefault(maximum, {
            "recordings": int(row["recordings"]),
            "values": {},
        })

        assert group["recordings"] == int(row["recordings"])

        group["values"][block] = float(row["mean_excess"])

    rows = []

    for maximum, group in sorted(groups.items()):

        values = group["values"]

        rows.append([
            maximum,
            group["recordings"],
            *[
                f"{values[b]:.5f}" if b in values else "--"
                for b in (1, 2, 3, 4, 6)
            ],
        ])

    write_table(
        filename="controlled-block-profiles.tex",
        caption=(
            "Mean boundary coherence excess across "
            "block sizes within fixed eligibility "
            "cohorts. Each row uses the same recordings "
            "at every reported scale. Dashes denote "
            "conditions outside the corresponding cohort."
        ),
        label="tab:controlled-block-profiles",
        alignment="rrrrrrr",
        headers=[
            r"$b_{\max}$",
            r"$N$",
            r"$b=1$",
            r"$b=2$",
            r"$b=3$",
            r"$b=4$",
            r"$b=6$",
        ],
        rows=rows,
        small=True,
    )


def main():
    global_semantic_organization()
    semantic_lag_profile()
    controlled_block_profiles()



def directional_progression():

    d = load_json("directional-progression-summary.json")

    rows = [
        ["Eligible recordings", d["eligible_recordings"]],
        ["Boundary window segments", d["boundary_window_segments"]],
        ["Cross-validation folds", d["cross_validation_folds"]],
        [
            "Mean held-out alignment",
            f"{d['mean_heldout_directional_alignment']:.6f}",
        ],
        [
            "Median held-out alignment",
            f"{d['median_heldout_directional_alignment']:.6f}",
        ],
        [
            "Positive alignment",
            f"{100*d['positive_alignment_fraction']:.2f}\\%",
        ],
        [
            "Randomized null mean",
            f"{d['random_reversal_null_mean']:.6f}",
        ],
        [
            "Randomized null standard deviation",
            f"{d['random_reversal_null_std']:.6f}",
        ],
        [
            "Permutation probability",
            f"{d['permutation_p']:.7f}",
        ],
    ]

    write_table(
        filename="directional-progression.tex",
        caption=(
            "Held-out directional alignment and "
            "randomized-orientation null measurements."
        ),
        label="tab:directional-progression",
        alignment="lr",
        headers=["Measurement", "Value"],
        rows=rows,
    )


def interior_directionality():

    data = load_json("interior-directionality-summary.json")

    rows = []

    for d in data:

        rows.append([
            d["trim_segments_each_end"],
            d["eligible_recordings"],
            f"{d['mean_alignment']:.5f}",
            f"{d['median_alignment']:.5f}",
            f"{100*d['positive_fraction']:.2f}",
            f"{d['permutation_p']:.7f}",
        ])

    write_table(
        filename="interior-directionality.tex",
        caption=(
            "Held-out directional alignment under "
            "progressive boundary removal within "
            "the fixed 605-recording population. "
            "Trim denotes the number of segments "
            "removed from each end."
        ),
        label="tab:interior-directionality",
        alignment="rrrrrr",
        headers=[
            "Trim",
            r"$N$",
            "Mean",
            "Median",
            r"Positive (\%)",
            r"$p$",
        ],
        rows=rows,
        small=True,
    )


def directional_transfer():

    data = load_tsv("directional-transfer.tsv")

    matrix = {
        (
            int(d["training_trim"]),
            int(d["testing_trim"]),
        ): float(d["mean_alignment"])
        for d in data
    }

    assert len(matrix) == 25
    assert all(int(d["recordings"]) == 605 for d in data)

    rows = []

    for r in range(5):

        values = []

        for s in range(5):

            value = f"{matrix[r, s]:.4f}"

            if r == s:
                value = r"\textbf{" + value + "}"

            values.append(value)

        rows.append([r, *values])

    write_table(
        filename="directional-transfer.tex",
        caption=(
            "Mean held-out directional alignment "
            "across training and testing trimming "
            "conditions. Rows denote training trim; "
            "columns denote testing trim. Bold values "
            "identify matched conditions, not "
            "necessarily column maxima."
        ),
        label="tab:directional-transfer",
        alignment="rrrrrr",
        headers=["Train", "0", "1", "2", "3", "4"],
        rows=rows,
    )


def positional_decoding():

    data = load_tsv("semantic-position-summary.tsv")

    rows = []

    for representation in (
        "absolute",
        "recording-centered",
    ):

        group = sorted(
            (
                d for d in data
                if d["representation"] == representation
            ),
            key=lambda d: int(d["trim_segments"]),
        )

        assert len(group) == 5

        for d in group:

            assert int(d["recordings"]) == 605

            rows.append([
                (
                    "Absolute"
                    if representation == "absolute"
                    else "Centred"
                ),
                d["trim_segments"],
                f"{float(d['mean_spearman_rho']):.4f}",
                f"{float(d['mean_kendall_tau']):.4f}",
                f"{float(d['mean_pairwise_order_accuracy']):.4f}",
                f"{float(d['mean_mean_absolute_error']):.4f}",
                f"{float(d['mean_baseline_absolute_error']):.4f}",
            ])

    write_table(
        filename="positional-decoding.tex",
        caption=(
            "Recording-level positional decoding "
            "performance under boundary removal. "
            "All conditions use the same 605 recordings. "
            "MAE denotes mean absolute positional error; "
            "null MAE denotes the constant midpoint "
            "prediction baseline."
        ),
        label="tab:positional-decoding",
        alignment="lrrrrrr",
        headers=[
            "Representation",
            "Trim",
            r"$\rho$",
            r"$\tau$",
            "Order",
            "MAE",
            "Null MAE",
        ],
        rows=rows,
        small=True,
    )


def main():
    global_semantic_organization()
    semantic_lag_profile()
    controlled_block_profiles()
    directional_progression()
    interior_directionality()
    directional_transfer()
    positional_decoding()


if __name__ == "__main__":
    main()
