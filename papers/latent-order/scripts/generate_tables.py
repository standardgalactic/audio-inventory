#!/usr/bin/env python3

import json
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


if __name__ == "__main__":
    main()
