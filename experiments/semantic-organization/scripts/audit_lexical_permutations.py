#!/usr/bin/env python3

import csv
from itertools import permutations as all_permutations
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.stats import pearsonr, spearmanr

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

SEED = 42
PERMUTATIONS = 2000
MIN_SEGMENTS = 4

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

population = read_tsv(
    DEST / "inventories/population.tsv"
)

segments = read_tsv(
    DEST / "inventories/embedding-segments.tsv"
)

neural = {
    r["recording_id"]: r
    for r in read_tsv(
        DEST / "results/short-permutation-audit.tsv"
    )
}

texts = {
    r["recording_id"]:
        (ROOT / r["analytical_path"])
        .read_text(encoding="utf-8")
        .split()
    for r in population
}

segments.sort(
    key=lambda r: int(r["embedding_index"])
)

documents = []
groups = defaultdict(list)

for index, row in enumerate(segments):

    assert index == int(row["embedding_index"])

    rid = row["recording_id"]
    offset = int(row["word_offset"])
    count = int(row["word_count"])

    words = texts[rid][offset:offset + count]

    assert len(words) == count

    documents.append(" ".join(words))
    groups[rid].append(index)

assert len(documents) == len(segments)
assert set(groups) == set(texts)
assert sum(int(r["word_count"]) for r in segments) == sum(int(r["whitespace_words"]) for r in population)

assert sum(
    len(d.split()) for d in documents
) == sum(int(r["whitespace_words"]) for r in population)

def fdr_correct(pvalues):

    pvalues = np.asarray(pvalues)
    order = np.argsort(pvalues)
    m = len(pvalues)

    adjusted = (
        pvalues[order] * m
        / np.arange(1, m + 1)
    )

    adjusted = np.minimum.accumulate(
        adjusted[::-1]
    )[::-1]

    result = np.empty(m)
    result[order] = np.minimum(adjusted, 1.0)

    return result

summaries = []

for mode, stopwords in (
    ("all-words", None),
    ("english-stopwords-removed", "english"),
):

    print("\nREPRESENTATION:", mode, flush=True)

    rng = np.random.default_rng(SEED)

    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words=stopwords,
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.95,
        max_features=100000,
        sublinear_tf=True,
        norm="l2",
        dtype=np.float32,
    )

    matrix = vectorizer.fit_transform(documents)

    print("Matrix shape:", matrix.shape)
    print("Nonzero features:", matrix.nnz)

    archived = {
        r["recording_id"]: r
        for r in read_tsv(
            DEST / f"results/lexical-sequential-{mode}.tsv"
        )
    }

    results = []
    lag_results = []

    for record in population:

        rid = record["recording_id"]
        indices = groups[rid]
        n = len(indices)

        if n < MIN_SEGMENTS:
            continue

        X = matrix[indices]

        S = (X @ X.T).toarray().astype(np.float64)

        observed = float(
            np.diag(S, k=1).mean()
        )

        expected = float(
            S[np.triu_indices(n, k=1)].mean()
        )

        excess = observed - expected

        original = archived[rid]

        assert int(original["segment_count"]) == n
        assert abs(
            float(original["lexical_coherence_excess"])
            - excess
        ) < 1e-6, rid

        archived_p = float(original["permutation_p"])

        if n <= 6:
            orders = np.asarray(
                list(all_permutations(range(n))),
                dtype=np.int64,
            )

            randomized = S[
                orders[:, :-1],
                orders[:, 1:],
            ].mean(axis=1)

            p = float(
                np.mean(randomized >= observed - 1e-12)
            )

            method = "exact enumeration"
        else:
            p = archived_p
            method = "archived Monte Carlo"

        results.append({
            "recording_id": rid,
            "title": record["title"],
            "population": record["population"],
            "chronology_time": record["chronology_time"],
            "segment_count": n,
            "lexical_observed_coherence": observed,
            "lexical_random_coherence": expected,
            "lexical_coherence_excess": excess,
            "neural_coherence_excess": float(
                neural[rid]["sequential_coherence_excess"]
            ),
            "neural_fdr_q": float(
                neural[rid]["fdr_q"]
            ),
            "permutation_p": p,
            "archived_p": archived_p,
            "archived_q": float(original["fdr_q"]),
            "audit_method": method,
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

    qvalues = fdr_correct([
        r["permutation_p"] for r in results
    ])

    for row, q in zip(results, qvalues):
        row["fdr_q"] = float(q)

    lexical_values = np.asarray([
        r["lexical_coherence_excess"]
        for r in results
    ])

    neural_values = np.asarray([
        r["neural_coherence_excess"]
        for r in results
    ])

    lexical_significant = qvalues < 0.05

    neural_significant = np.asarray([
        r["neural_fdr_q"] < 0.05
        for r in results
    ])

    summary = {
        "representation": mode,
        "eligible_recordings": len(results),
        "segment_count": len(documents),
        "feature_count": matrix.shape[1],
        "mean_lexical_coherence_excess": float(
            lexical_values.mean()
        ),
        "median_lexical_coherence_excess": float(
            np.median(lexical_values)
        ),
        "positive_lexical_fraction": float(
            np.mean(lexical_values > 0)
        ),
        "lexical_significant": int(
            lexical_significant.sum()
        ),
        "neural_significant": int(
            neural_significant.sum()
        ),
        "both_significant": int(
            (lexical_significant & neural_significant).sum()
        ),
        "lexical_only_significant": int(
            (lexical_significant & ~neural_significant).sum()
        ),
        "neural_only_significant": int(
            (~lexical_significant & neural_significant).sum()
        ),
        "neither_significant": int(
            (~lexical_significant & ~neural_significant).sum()
        ),
        "pearson_correlation": float(
            pearsonr(lexical_values, neural_values).statistic
        ),
        "spearman_correlation": float(
            spearmanr(lexical_values, neural_values).statistic
        ),
    }

    write_tsv(
        DEST / f"results/lexical-sequential-audited-{mode}.tsv",
        results,
    )

    write_tsv(
        DEST / f"results/lexical-lag-audited-{mode}.tsv",
        lag_results,
    )

    summaries.append(summary)

    print(json.dumps(summary, indent=2))

(
    DEST / "results/lexical-sequential-audited-summary.json"
).write_text(
    json.dumps(summaries, indent=2) + "\n"
)
