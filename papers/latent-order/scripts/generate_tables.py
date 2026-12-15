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

        assert sum(sizes) == 850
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


if __name__ == "__main__":
    main()
