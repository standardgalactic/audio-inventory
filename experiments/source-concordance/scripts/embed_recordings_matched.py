#!/usr/bin/env python3

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path.home() / "audio-inventory"
ENGINE = Path.home() / "corpus-engine"

sys.path.insert(0, str(ENGINE))

from corpus_engine.embedding import (
    CachedEmbedder,
    fingerprint,
    normalize,
)

from corpus_engine.tokenization import (
    GGUFTokenizer,
    resolve_ollama_model,
    file_sha256,
)

from generate_fulltext_embeddings import (
    MODEL,
    PREFIX,
    CHUNK_SIZE,
    OVERLAP,
    section_chunks,
    save_vectors,
    write_json,
)

SEM = ROOT / "experiments/semantic-organization"
DEST = ROOT / "experiments/source-concordance"

MANUSCRIPTS = (
    ENGINE
    / "experiments/comprehensive-topic-geometry/embeddings"
    / "comprehensive-fulltext-geometry-v1/a57dfb4a3a984491"
)

VERSION = "matched-recording-geometry-v1"
DIMENSION = 768


def validate(vectors, count):
    assert vectors.shape == (count, DIMENSION)
    assert np.isfinite(vectors).all()
    assert np.allclose(
        np.linalg.norm(vectors, axis=1),
        1.0,
        atol=1e-5,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--reuse-only", action="store_true")
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()

    if args.limit is not None:
        assert args.limit > 0

    assert args.batch_size > 0

    manifest = json.loads(
        (MANUSCRIPTS / "run-manifest.json").read_text()
    )

    implementations = {
        "chunking_module_sha256":
            ENGINE / "generate_fulltext_embeddings.py",
        "embedding_module_sha256":
            ENGINE / "corpus_engine/embedding.py",
        "tokenization_module_sha256":
            ENGINE / "corpus_engine/tokenization.py",
    }

    for key, path in implementations.items():
        actual = file_sha256(path)

        if actual != manifest[key]:
            raise RuntimeError(
                f"Implementation changed: {path}\n"
                f"Expected: {manifest[key]}\n"
                f"Actual:   {actual}"
            )

    assert MODEL.removesuffix(":latest") == manifest["embedding"]["model"].removesuffix(":latest")
    assert PREFIX == manifest["embedding"]["prefix"]
    assert CHUNK_SIZE == manifest["chunk_size"]
    assert OVERLAP == manifest["overlap"]

    tokenizer = GGUFTokenizer(
        resolve_ollama_model(MODEL)
    )

    assert (
        tokenizer.fingerprint()
        == manifest["tokenizer_sha256"]
    )

    embedder = CachedEmbedder(
        MODEL,
        DEST / "representations/embedding-cache",
        prefix=PREFIX,
        batch_size=args.batch_size,
    )

    assert embedder.identity == manifest["embedding"], (
        embedder.identity,
        manifest["embedding"],
    )

    print("Manuscript representation policy verified.")

    population_path = SEM / "inventories/population.tsv"

    with population_path.open() as f:
        population = list(
            csv.DictReader(f, delimiter="\t")
        )

    population.sort(key=lambda r: r["recording_id"])

    assert len(population) == 839
    assert len({
        r["recording_id"] for r in population
    }) == 839

    identity = {
        "version": VERSION,
        "population_sha256": file_sha256(population_path),
        "manuscript_run_identity": manifest["run_identity"],
        "embedding": embedder.identity,
        "tokenizer_sha256": tokenizer.fingerprint(),
        "chunk_size": CHUNK_SIZE,
        "overlap": OVERLAP,
        "chunking_policy": "continuous_fulltext",
        "pooling": "normalized_mean",
        "dimension": DIMENSION,
        "runner_sha256": file_sha256(__file__),
        **{
            key: file_sha256(path)
            for key, path in implementations.items()
        },
    }

    run_id = fingerprint(identity)

    output = (
        DEST / "representations"
        / VERSION / run_id[:16]
    )

    completed = output / "completed"
    completed.mkdir(parents=True, exist_ok=True)

    write_json(
        output / "run-manifest.json",
        {**identity, "run_identity": run_id},
    )

    if args.limit is not None:
        population = population[:args.limit]


    previous = (
        DEST / "representations" / VERSION
        / "67b5c2f1e8e2f8e8"
    )

    if previous.exists() and previous != output:
        import shutil

        old = json.loads(
            (previous / "run-manifest.json").read_text()
        )

        ignored = {
            "population_sha256",
            "runner_sha256",
            "run_identity",
        }

        assert {
            k: v for k, v in old.items()
            if k not in ignored
        } == {
            k: v for k, v in identity.items()
            if k not in ignored
        }, "Representation policy mismatch"

        migrated = 0

        for r in population:
            rid = r["recording_id"]
            src = previous / "completed" / f"{rid}.npz"
            meta = src.with_suffix(".json")

            record = json.loads(meta.read_text())

            assert record["recording_id"] == rid
            assert record["run_identity"] == old["run_identity"]
            assert record["vectors_file"] == src.name

            assert (
                record["text_sha256"]
                == r["analytical_sha256"]
                == file_sha256(ROOT / r["analytical_path"])
            ), rid

            assert (
                file_sha256(src)
                == record["vectors_sha256"]
            ), rid

            with np.load(src, allow_pickle=False) as z:
                validate(z["chunks"], record["chunk_count"])
                validate(z["normalized_mean"][None, :], 1)
                validate(z["componentwise_max"][None, :], 1)

                assert len(record["chunks"]) == len(z["chunks"])
                assert np.allclose(
                    z["centroid_distances"],
                    1.0 - np.clip(
                        z["chunks"] @ z["normalized_mean"],
                        -1.0, 1.0
                    ),
                    atol=1e-6,
                )

            target = completed / src.name
            shutil.copyfile(src, target)

            assert file_sha256(target) == record["vectors_sha256"]

            record.update({
                "run_identity": run_id,
                "title": r["title"],
                "population": r["population"],
                "chronology_time": r["chronology_time"],
                "chronology_source": r["chronology_source"],
                "text_path": r["analytical_path"],
            })

            write_json(target.with_suffix(".json"), record)
            migrated += 1

        print(f"Migrated {migrated} validated checkpoints.")

    records = []
    started = time.monotonic()

    for i, recording in enumerate(population, 1):
        rid = recording["recording_id"]
        path = ROOT / recording["analytical_path"]

        text_hash = file_sha256(path)

        assert text_hash == recording["analytical_sha256"], (
            f"Transcript hash mismatch: {rid}"
        )

        metadata_path = completed / f"{rid}.json"
        vectors_path = completed / f"{rid}.npz"

        cached = False

        if metadata_path.exists() and vectors_path.exists():
            try:
                record = json.loads(
                    metadata_path.read_text()
                )

                cached = (
                    record["run_identity"] == run_id
                    and record["recording_id"] == rid
                    and record["text_sha256"] == text_hash
                    and record["vectors_sha256"]
                    == file_sha256(vectors_path)
                )

                if cached:
                    with np.load(
                        vectors_path,
                        allow_pickle=False,
                    ) as z:
                        validate(
                            z["chunks"],
                            record["chunk_count"],
                        )
                        validate(
                            z["normalized_mean"][None, :],
                            1,
                        )

            except (
                ValueError,
                OSError,
                KeyError,
                AssertionError,
            ):
                cached = False

        if cached:
            records.append(record)
            print(
                f"[{i}/{len(population)}] cached "
                f"{recording['title'][:65]}",
                flush=True,
            )
            continue

        if args.reuse_only:
            raise RuntimeError(f"No validated checkpoint for {rid}")

        before = time.monotonic()

        text = path.read_text(encoding="utf-8")

        chunks = list(
            section_chunks(tokenizer, text, "fulltext")
        )

        assert chunks, rid

        vectors = embedder.embed([
            c["text"] for c in chunks
        ])

        validate(vectors, len(chunks))

        raw_mean = vectors.mean(axis=0)
        centroid = normalize(raw_mean)

        maximum = normalize(vectors.max(axis=0))

        distances = 1.0 - np.clip(
            vectors @ centroid,
            -1.0,
            1.0,
        )

        save_vectors(
            vectors_path,
            {
                "chunks": vectors,
                "normalized_mean": centroid,
                "componentwise_max": maximum,
                "centroid_distances": distances,
            },
        )

        record = {
            "run_identity": run_id,
            "recording_id": rid,
            "title": recording["title"],
            "population": recording["population"],
            "chronology_time": recording["chronology_time"],
            "chronology_source": recording["chronology_source"],
            "text_path": recording["analytical_path"],
            "text_sha256": text_hash,
            "words": len(text.split()),
            "source_tokens": chunks[-1]["token_end"],
            "chunk_count": len(chunks),
            "embedding_dimension": DIMENSION,
            "mean_resultant_length": float(
                np.linalg.norm(raw_mean)
            ),
            "semantic_dispersion": float(
                distances.mean()
            ),
            "chunks": [
                {
                    k: v for k, v in c.items()
                    if k != "text"
                }
                for c in chunks
            ],
            "vectors_file": vectors_path.name,
            "vectors_sha256": file_sha256(vectors_path),
        }

        write_json(metadata_path, record)
        records.append(record)

        print(
            f"[{i}/{len(population)}] "
            f"{len(chunks)} chunks | "
            f"{time.monotonic() - before:.1f}s | "
            f"{recording['title'][:65]}",
            flush=True,
        )

    destination = output / (
        f"pilot-{args.limit}"
        if args.limit is not None
        else "full"
    )

    destination.mkdir(exist_ok=True)

    means = []
    maxima = []
    all_chunks = []
    offset = 0

    for row, record in enumerate(records):
        with np.load(
            completed / record["vectors_file"],
            allow_pickle=False,
        ) as z:
            means.append(z["normalized_mean"])
            maxima.append(z["componentwise_max"])
            all_chunks.append(z["chunks"])

        record["matrix_row"] = row
        record["chunk_start"] = offset
        offset += record["chunk_count"]
        record["chunk_end"] = offset

    matrix = np.stack(means)
    passages = np.concatenate(all_chunks, axis=0)

    validate(matrix, len(records))
    validate(passages, offset)

    save_vectors(
        destination / "recording-embeddings.npz",
        {
            "normalized_mean": matrix,
            "componentwise_max": np.stack(maxima),
            "chunks": passages,
        },
    )

    write_json(
        destination / "recording-index.json",
        records,
    )

    summary = {
        "run_identity": run_id,
        "manuscript_run_identity": manifest["run_identity"],
        "recordings": len(records),
        "total_chunks": offset,
        "total_words": sum(r["words"] for r in records),
        "total_source_tokens": sum(
            r["source_tokens"] for r in records
        ),
        "recording_matrix_shape": list(matrix.shape),
        "passage_matrix_shape": list(passages.shape),
        "cache_hits": embedder.cache_hits,
        "generated_vectors": embedder.generated_vectors,
        "api_calls": embedder.api_calls,
        "elapsed_seconds": time.monotonic() - started,
        "matrix_sha256": file_sha256(
            destination / "recording-embeddings.npz"
        ),
        "index_sha256": file_sha256(
            destination / "recording-index.json"
        ),
        "numerical_validation": "passed",
    }

    write_json(destination / "audit.json", summary)

    print(json.dumps(summary, indent=2))
    print("Output:", destination)


if __name__ == "__main__":
    main()
