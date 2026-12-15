#!/usr/bin/env python3

from collections import defaultdict
from statistics import mean

from generate_tables import load_tsv, write_table


def method_label(method, weight):
    if method == "hybrid":
        return rf"Hybrid ($\lambda={float(weight):g}$)"

    return {
        "random": "Random",
        "positional-sort": "Positional",
        "semantic-only": "Semantic",
        "semantic-oriented": "Oriented",
    }[method]


def method_key(method, weight):
    return (
        method,
        float(weight) if method == "hybrid" else 0.0,
    )


def reconstruction_performance():

    data = load_tsv("sequence-reconstruction.tsv")

    metrics = [
        "pairwise_order_accuracy",
        "orientation_free_accuracy",
        "directed_adjacency_recovery",
        "undirected_adjacency_recovery",
        "exact_reconstruction",
    ]

    groups = defaultdict(list)

    for d in data:
        key = (
            int(d["trim_segments"]),
            *method_key(d["method"], d["lambda"]),
        )
        groups[key].append(d)

    assert len(data) == 16497
    assert len(groups) == 27

    rows = []

    for (trim, method, weight), group in groups.items():

        assert len(group) == 611

        rows.append([
            trim,
            method_label(method, weight),
            *[
                f"{mean(float(d[m]) for d in group):.4f}"
                for m in metrics
            ],
        ])

    write_table(
        filename="reconstruction-performance.tex",
        caption=(
            "Mean reconstruction performance for the "
            "611-recording controlled population. "
            "Pairwise denotes ordinary pairwise order accuracy; "
            "Orientation-free denotes orientation-free ordinal accuracy; "
            "Directed and Undirected, adjacency recovery; "
            "Exact, the fraction of exactly reconstructed "
            "sequences."
        ),
        label="tab:reconstruction-performance",
        alignment="rlrrrrr",
        headers=[
            "Trim", "Method", "Pairwise", "Orientation-free",
            "Directed", "Undirected", "Exact",
        ],
        rows=rows,
        small=True,
    )


def normalized_reconstruction():

    data = load_tsv("normalized-reconstruction.tsv")

    metrics = [
        "ordinal_recoverability",
        "directed_recoverability",
        "undirected_recoverability",
    ]

    groups = defaultdict(list)

    for d in data:
        key = (
            int(d["trim_segments"]),
            *method_key(d["method"], d["lambda"]),
        )
        groups[key].append(d)

    assert len(groups) == 27

    rows = []

    for (trim, method, weight), group in groups.items():

        assert len(group) == 611

        rows.append([
            trim,
            method_label(method, weight),
            *[
                f"{mean(float(d[m]) for d in group):.4f}"
                for m in metrics
            ],
        ])

    write_table(
        filename="normalized-reconstruction.tex",
        caption=(
            "Mean chance-normalized relational recovery. "
            "Normalization is performed independently "
            "for each recording before aggregation."
        ),
        label="tab:normalized-reconstruction",
        alignment="rlrrr",
        headers=[
            "Trim", "Method",
            r"$R_P$", r"$R_D$", r"$R_U$",
        ],
        rows=rows,
        small=True,
    )


def reconstruction_frontier():

    data = load_tsv("reconstruction-frontier.tsv")

    rows = []

    for d in data:

        if int(d["dominator_count"]) != 0:
            continue

        rows.append([
            d["trim_segments"],
            method_label(d["method"], d["lambda"]),
            f"{float(d['ordinal_accuracy']):.6f}",
            f"{float(d['directed_adjacency']):.6f}",
        ])

    assert len(rows) == 5

    write_table(
        filename="reconstruction-frontier.tex",
        caption=(
            "Empirical nondominated configurations "
            "under mean ordinal accuracy and mean "
            "directed adjacency recovery."
        ),
        label="tab:reconstruction-frontier",
        alignment="rlrr",
        headers=[
            "Trim", "Method", "Order", "Directed",
        ],
        rows=rows,
    )


def paired_reconstruction_comparison():

    data = load_tsv("reconstruction-comparison.tsv")

    conditions = {
        (0, 1.0),
        (2, 0.3),
        (2, 1.0),
        (4, 0.3),
        (4, 1.0),
    }

    metrics = {
        "pairwise_order_accuracy": "Order",
        "directed_adjacency_recovery": "Directed",
    }

    rows = []

    for d in data:

        if d["method"] != "hybrid":
            continue

        trim = int(d["trim_segments"])
        weight = float(d["lambda"])

        if (trim, weight) not in conditions:
            continue

        if d["metric"] not in metrics:
            continue

        assert int(d["recordings"]) == 611

        rows.append([
            trim,
            f"{weight:g}",
            metrics[d["metric"]],
            f"{float(d['mean_improvement']):+.5f}",
            f"{float(d['lower_95']):+.5f}",
            f"{float(d['upper_95']):+.5f}",
        ])

    assert len(rows) == 10, (
        f"Expected ten comparison rows; got {len(rows)}. "
        "Inspect the metric names in the comparison TSV."
    )

    write_table(
        filename="paired-reconstruction-comparison.tex",
        caption=(
            "Paired mean improvements over positional "
            "sorting, with marginal 95 percent percentile "
            "bootstrap intervals from 5,000 recording-level "
            "resamples."
        ),
        label="tab:paired-reconstruction-comparison",
        alignment="rrlrrr",
        headers=[
            "Trim", r"$\lambda$", "Metric",
            "Difference", "Lower", "Upper",
        ],
        rows=rows,
        small=True,
    )


def main():
    reconstruction_performance()
    normalized_reconstruction()
    reconstruction_frontier()
    paired_reconstruction_comparison()


if __name__ == "__main__":
    main()
