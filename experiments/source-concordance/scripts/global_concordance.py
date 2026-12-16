#!/usr/bin/env python3

import csv
import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
ENGINE = Path.home() / "corpus-engine"
DEST = ROOT / "experiments/source-concordance"

RECORDINGS = (
    DEST / "representations"
    / "matched-recording-geometry-v1"
    / "d07e58cb5e56d3b3"
    / "full"
)

MANUSCRIPTS = (
    ENGINE / "experiments"
    / "comprehensive-topic-geometry"
    / "embeddings"
    / "comprehensive-fulltext-geometry-v1"
    / "a57dfb4a3a984491"
    / "full"
)

TOP_K = 30


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, rows):
    assert rows
    with path.open("w", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0]),
            delimiter="\t",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def load_archive(directory, kind):
    index_path = directory / f"{kind}-index.json"
    matrix_path = directory / f"{kind}-embeddings.npz"

    index = json.loads(index_path.read_text())

    with np.load(matrix_path, allow_pickle=False) as archive:
        matrix = archive["normalized_mean"].astype(np.float64)

    assert isinstance(index, list)
    assert len(index) == len(matrix)
    assert matrix.shape[1] == 768
    assert np.isfinite(matrix).all()

    norms = np.linalg.norm(matrix, axis=1)

    assert np.allclose(norms, 1.0, atol=1e-5)

    matrix /= norms[:, None]

    for i, row in enumerate(index):
        assert row["matrix_row"] == i

    key = f"{kind}_id"
    assert len({r[key] for r in index}) == len(index)

    return index, matrix, {
        "matrix_sha256": sha256(matrix_path),
        "index_sha256": sha256(index_path),
        "shape": list(matrix.shape),
    }


def main():
    recordings, R, r_provenance = load_archive(
        RECORDINGS, "recording"
    )

    manuscripts, M, m_provenance = load_archive(
        MANUSCRIPTS, "manuscript"
    )

    assert len(recordings) == 850
    assert len(manuscripts) == 1419

    corrections = {
        r["recording_id"]: r["canonical_title"]
        for r in read_tsv(
            DEST / "inventories/title-corrections.tsv"
        )
    }

    overrides = {
        r["recording_id"]: r
        for r in read_tsv(
            DEST / "inventories/source-authorship-overrides.tsv"
        )
    }

    recording_ids = {r["recording_id"] for r in recordings}

    assert set(corrections) <= recording_ids
    assert set(overrides) <= recording_ids

    excluded = {
        rid for rid, row in overrides.items()
        if row["authored_concordance_eligible"].lower() == "false"
    }

    S = R @ M.T

    assert S.shape == (850, 1419)
    assert np.isfinite(S).all()
    assert np.max(S) <= 1.000001
    assert np.min(S) >= -1.000001

    np.save(
        DEST / "representations/global-centroid-similarity.npy",
        S.astype(np.float32),
    )

    recording_axis = []
    manuscript_axis = []

    for i, r in enumerate(recordings):
        rid = r["recording_id"]

        recording_axis.append({
            "matrix_row": i,
            "recording_id": rid,
            "original_title": r["title"],
            "canonical_title": corrections.get(rid, r["title"]),
            "population": r["population"],
            "chronology_time": r["chronology_time"],
            "authored_concordance_eligible": str(
                rid not in excluded
            ).lower(),
        })

    for j, m in enumerate(manuscripts):
        manuscript_axis.append({
            "matrix_column": j,
            "manuscript_id": m["manuscript_id"],
            "title": m["title"],
            "date": m.get("date") or "",
            "date_basis": m.get("date_basis") or "",
            "date_precision": m.get("date_precision") or "",
        })

    write_tsv(
        DEST / "inventories/recording-matrix-axis.tsv",
        recording_axis,
    )

    write_tsv(
        DEST / "inventories/manuscript-matrix-axis.tsv",
        manuscript_axis,
    )

    candidates = []
    best_matches = []
    diagnostics = []

    for i, r in enumerate(recording_axis):
        scores = S[i]

        order = np.argsort(
            -scores, kind="stable"
        )

        best = int(order[0])
        second = int(order[1])

        mean = float(scores.mean())
        std = float(scores.std())

        eligible = (
            r["authored_concordance_eligible"] == "true"
        )

        diagnostics.append({
            "recording_id": r["recording_id"],
            "recording_title": r["canonical_title"],
            "authored_concordance_eligible":
                r["authored_concordance_eligible"],
            "nearest_manuscript_id":
                manuscripts[best]["manuscript_id"],
            "nearest_manuscript_title":
                manuscripts[best]["title"],
            "maximum_similarity": float(scores[best]),
            "second_similarity": float(scores[second]),
            "top1_margin": float(
                scores[best] - scores[second]
            ),
            "mean_similarity": mean,
            "similarity_std": std,
        })

        if not eligible:
            continue

        for rank, j in enumerate(order[:TOP_K], 1):
            j = int(j)
            m = manuscripts[j]
            score = float(scores[j])

            row = {
                "recording_id": r["recording_id"],
                "recording_title": r["canonical_title"],
                "recording_time": r["chronology_time"],
                "manuscript_id": m["manuscript_id"],
                "manuscript_title": m["title"],
                "manuscript_date": m.get("date") or "",
                "global_rank": rank,
                "global_similarity": score,
                "within_recording_z": (
                    (score - mean) / std if std else 0.0
                ),
                "distance_from_best": float(
                    scores[best] - score
                ),
                "candidate_basis": "global-centroid",
            }

            candidates.append(row)

            if rank == 1:
                best_matches.append(row)

    write_tsv(
        DEST / "candidates/global-centroid-candidates.tsv",
        candidates,
    )

    write_tsv(
        DEST / "results/global-nearest-manuscripts.tsv",
        best_matches,
    )

    write_tsv(
        DEST / "results/global-similarity-diagnostics.tsv",
        diagnostics,
    )

    def describe(values):
        values = np.asarray(values)
        return {
            "minimum": float(values.min()),
            "p05": float(np.quantile(values, 0.05)),
            "p25": float(np.quantile(values, 0.25)),
            "median": float(np.median(values)),
            "mean": float(values.mean()),
            "p75": float(np.quantile(values, 0.75)),
            "p95": float(np.quantile(values, 0.95)),
            "maximum": float(values.max()),
        }

    eligible_diagnostics = [
        d for d in diagnostics
        if d["authored_concordance_eligible"] == "true"
    ]

    summary = {
        "recordings": len(recordings),
        "manuscripts": len(manuscripts),
        "pairwise_comparisons": int(S.size),
        "matrix_shape": list(S.shape),
        "excluded_recordings": sorted(excluded),
        "eligible_recordings": len(best_matches),
        "title_corrections": len(corrections),
        "candidates_per_recording": TOP_K,
        "candidate_associations": len(candidates),
        "distinct_nearest_manuscripts": len({
            r["manuscript_id"] for r in best_matches
        }),
        "all_pair_similarities": describe(S.ravel()),
        "eligible_nearest_similarities": describe([
            d["maximum_similarity"]
            for d in eligible_diagnostics
        ]),
        "eligible_top1_margins": describe([
            d["top1_margin"]
            for d in eligible_diagnostics
        ]),
        "recording_archive": r_provenance,
        "manuscript_archive": m_provenance,
        "interpretation": (
            "Semantic candidate retrieval, "
            "not verified historical derivation"
        ),
    }

    path = DEST / "results/global-concordance-summary.json"
    path.write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
