#!/usr/bin/env python3

import csv
import json
from pathlib import Path

import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import NMF

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (DEST / "inventories/population.tsv").open(
    encoding="utf-8"
) as f:
    records = list(csv.DictReader(f, delimiter="\t"))

documents = [
    (ROOT / r["analytical_path"]).read_text(
        encoding="utf-8"
    )
    for r in records
]

vectorizer = TfidfVectorizer(
    lowercase=True,
    stop_words="english",
    ngram_range=(1, 2),
    min_df=3,
    max_df=0.85,
    max_features=60000,
    sublinear_tf=True,
    dtype=np.float32,
)

matrix = vectorizer.fit_transform(documents)
terms = vectorizer.get_feature_names_out()

print("Documents:", matrix.shape[0])
print("Lexical features:", matrix.shape[1])
print("Nonzero entries:", matrix.nnz)

for k in (8, 12, 16, 24, 32):

    print(f"\nFitting {k} topics", flush=True)

    model = NMF(
        n_components=k,
        init="nndsvda",
        random_state=42,
        max_iter=400,
    )

    weights = model.fit_transform(matrix)

    totals = weights.sum(axis=1, keepdims=True)

    proportions = np.divide(
        weights,
        totals,
        out=np.zeros_like(weights),
        where=totals > 0,
    )

    assignments = proportions.argmax(axis=1)

    topics = []

    for topic in range(k):

        top_terms = np.argsort(
            model.components_[topic]
        )[-20:][::-1]

        representatives = np.argsort(
            proportions[:, topic]
        )[-8:][::-1]

        entry = {
            "topic": topic,
            "dominant_recordings": int(
                (assignments == topic).sum()
            ),
            "terms": [
                str(terms[i]) for i in top_terms
            ],
            "representatives": [
                {
                    "recording_id": records[i]["recording_id"],
                    "title": records[i]["title"],
                    "topic_weight": float(
                        proportions[i, topic]
                    ),
                }
                for i in representatives
            ],
        }

        topics.append(entry)

        print(
            f"{topic:2d} "
            f"({entry['dominant_recordings']:3d}) "
            + ", ".join(entry["terms"][:10])
        )

    result = {
        "method": "tfidf-nmf",
        "topic_count": k,
        "recording_count": len(records),
        "feature_count": matrix.shape[1],
        "iterations": int(model.n_iter_),
        "reconstruction_error": float(
            model.reconstruction_err_
        ),
        "topics": topics,
    }

    target = DEST / "results" / f"lexical-topics-{k}.json"

    target.write_text(
        json.dumps(result, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )

    target = (
        DEST / "classifications"
        / f"lexical-topic-weights-{k}.tsv"
    )

    with target.open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.writer(
            f, delimiter="\t", lineterminator="\n"
        )

        writer.writerow([
            "recording_id",
            "dominant_topic",
            *[f"topic_{i}" for i in range(k)],
        ])

        for i, r in enumerate(records):
            writer.writerow([
                r["recording_id"],
                int(assignments[i]),
                *[
                    f"{v:.8f}" for v in proportions[i]
                ],
            ])

    print("Iterations:", model.n_iter_)
    print("Reconstruction error:", model.reconstruction_err_)
