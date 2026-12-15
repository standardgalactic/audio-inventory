#!/usr/bin/env python3

import csv
import hashlib
import json
import time
import urllib.request
import urllib.error
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

MODEL = "nomic-embed-text:latest"
MODEL_ID = "0a109f422b47"
DIMENSIONS = 768
SEGMENT_WORDS = 512
BATCH_SIZE = 16
PREFIX = "search_document: "

CHECKPOINTS = DEST / "embeddings/checkpoints"
CHECKPOINTS.mkdir(parents=True, exist_ok=True)

with (DEST / "inventories/population.tsv").open(
    encoding="utf-8"
) as f:
    records = list(csv.DictReader(f, delimiter="\t"))

configuration = {
    "model": MODEL,
    "model_id": MODEL_ID,
    "dimensions": DIMENSIONS,
    "segment_words": SEGMENT_WORDS,
    "batch_size": BATCH_SIZE,
    "prefix": PREFIX,
    "overlap_words": 0,
    "truncate": False,
    "centroid_weighting": "whitespace-word-count",
    "normalization": "l2",
}

configuration_hash = hashlib.sha256(
    json.dumps(
        configuration,
        sort_keys=True,
    ).encode()
).hexdigest()

def normalize(matrix):
    norms = np.linalg.norm(
        matrix, axis=-1, keepdims=True
    )

    if np.any(norms == 0):
        raise ValueError("Zero-length embedding")

    return matrix / norms

def embed_raw(segments):

    payload = {
        "model": MODEL,
        "input": [
            PREFIX + segment
            for segment in segments
        ],
        "truncate": False,
        "keep_alive": "30m",
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/embed",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(
            request, timeout=300
        ) as response:
            result = json.load(response)

    except urllib.error.HTTPError as exc:
        body = exc.read().decode(
            "utf-8", errors="replace"
        )

        if (
            exc.code == 400
            and "context length" in body.lower()
        ):
            raise ContextLengthError(body) from exc

        raise RuntimeError(
            f"Ollama HTTP {exc.code}: {body}"
        ) from exc

    matrix = np.asarray(
        result["embeddings"],
        dtype=np.float32,
    )

    expected = (len(segments), DIMENSIONS)

    if matrix.shape != expected:
        raise ValueError(
            f"Unexpected embedding shape: {matrix.shape}"
        )

    if not np.isfinite(matrix).all():
        raise ValueError("Nonfinite embedding values")

    return normalize(matrix)

class ContextLengthError(Exception):
    pass


SUBDIVISIONS = (
    DEST / "inventories/embedding-subdivisions.jsonl"
)


def embed(segments, segment_offset=0, depth=0):

    try:
        return embed_raw(segments)

    except ContextLengthError:

        if len(segments) > 1:

            midpoint = len(segments) // 2

            left = embed(
                segments[:midpoint],
                segment_offset,
                depth,
            )

            right = embed(
                segments[midpoint:],
                segment_offset + midpoint,
                depth,
            )

            return np.concatenate(
                [left, right], axis=0
            )

        words = segments[0].split()

        if len(words) < 2:
            raise RuntimeError(
                "Context violation in indivisible segment"
            )

        midpoint = len(words) // 2

        parts = [
            " ".join(words[:midpoint]),
            " ".join(words[midpoint:]),
        ]

        lengths = [
            midpoint,
            len(words) - midpoint,
        ]

        event = {
            "recording_id": rid,
            "title": record["title"],
            "segment_index": segment_offset,
            "subdivision_depth": depth,
            "original_words": len(words),
            "subdivision_words": lengths,
            "reason": "model-context-length",
        }

        with SUBDIVISIONS.open(
            "a", encoding="utf-8"
        ) as f:
            f.write(
                json.dumps(
                    event, ensure_ascii=False
                ) + "\n"
            )

        print(
            f"ADAPTIVE SUBDIVISION: "
            f"{rid} segment={segment_offset} "
            f"words={len(words)} "
            f"parts={lengths}",
            flush=True,
        )

        vectors = [
            embed(
                [part],
                segment_offset,
                depth + 1,
            )[0]
            for part in parts
        ]

        centroid = np.average(
            np.asarray(vectors),
            axis=0,
            weights=lengths,
        ).astype(np.float32)

        return normalize(centroid)[None, :]


start = time.perf_counter()

computed = 0
reused = 0
total_segments = 0

for index, record in enumerate(records, 1):

    rid = record["recording_id"]

    path = ROOT / record["analytical_path"]
    raw = path.read_bytes()

    text_hash = hashlib.sha256(raw).hexdigest()

    if text_hash != record["analytical_sha256"]:
        raise ValueError(
            f"Analytical text changed: {rid}"
        )

    checkpoint = CHECKPOINTS / f"{rid}.npz"

    if checkpoint.exists():

        with np.load(
            checkpoint, allow_pickle=False
        ) as saved:

            compatible = (
                saved["configuration_hash"].item()
                == configuration_hash
                and saved["text_hash"].item()
                == text_hash
            )

            if compatible:
                total_segments += len(
                    saved["embeddings"]
                )
                reused += 1
                continue

    words = raw.decode("utf-8").split()

    segments = []
    lengths = []
    offsets = []

    for offset in range(
        0, len(words), SEGMENT_WORDS
    ):

        segment = words[
            offset:offset + SEGMENT_WORDS
        ]

        segments.append(" ".join(segment))
        lengths.append(len(segment))
        offsets.append(offset)

    matrices = []

    for offset in range(
        0, len(segments), BATCH_SIZE
    ):

        batch = segments[
            offset:offset + BATCH_SIZE
        ]

        try:
            matrices.append(embed(batch, offset))
        except Exception:
            print(
                f"Failed recording: {index}/{len(records)}",
                flush=True,
            )
            print("Recording ID:", rid, flush=True)
            print("Title:", record["title"], flush=True)
            print("Segment offset:", offset, flush=True)
            print("Analytical path:", path, flush=True)
            raise

    matrix = np.concatenate(matrices, axis=0)

    lengths = np.asarray(
        lengths, dtype=np.int32
    )

    centroid = np.average(
        matrix,
        axis=0,
        weights=lengths,
    )

    centroid = normalize(
        centroid.astype(np.float32)
    )

    temporary = checkpoint.with_suffix(".tmp")

    with temporary.open("wb") as f:

        np.savez_compressed(
            f,
            embeddings=matrix,
            centroid=centroid,
            segment_lengths=lengths,
            segment_offsets=np.asarray(
                offsets, dtype=np.int32
            ),
            text_hash=text_hash,
            configuration_hash=configuration_hash,
        )

    temporary.replace(checkpoint)

    computed += 1
    total_segments += len(matrix)

    elapsed = time.perf_counter() - start

    print(
        f"[{index:4d}/{len(records)}] "
        f"{len(matrix):3d} segments "
        f"{elapsed:8.1f}s "
        f"{record['title']}",
        flush=True,
    )

print()
print("ASSEMBLING EMBEDDING POPULATION")

centroids = []
all_segments = []
segment_rows = []
recording_rows = []

for record in records:

    rid = record["recording_id"]

    with np.load(
        CHECKPOINTS / f"{rid}.npz",
        allow_pickle=False,
    ) as saved:

        matrix = saved["embeddings"]
        centroid = saved["centroid"]
        lengths = saved["segment_lengths"]
        offsets = saved["segment_offsets"]

    centroids.append(centroid)

    similarities = np.clip(
        matrix @ centroid,
        -1.0,
        1.0,
    )

    dispersion = np.average(
        1.0 - similarities,
        weights=lengths,
    )

    if len(matrix) > 1:

        adjacent = np.clip(
            np.sum(
                matrix[:-1] * matrix[1:],
                axis=1,
            ),
            -1.0,
            1.0,
        )

        angles = np.arccos(adjacent)

        path_length = float(angles.sum())
        mean_displacement = float(angles.mean())
        mean_adjacent_similarity = float(
            adjacent.mean()
        )

    else:

        path_length = 0.0
        mean_displacement = None
        mean_adjacent_similarity = None

    recording_rows.append({
        "recording_id": rid,
        "title": record["title"],
        "population": record["population"],
        "chronology_time": record["chronology_time"],
        "word_count": record["word_count"],
        "segment_count": len(matrix),
        "semantic_dispersion": float(dispersion),
        "semantic_path_length": path_length,
        "mean_angular_displacement": mean_displacement,
        "mean_adjacent_similarity": mean_adjacent_similarity,
        "opening_closing_similarity": float(
            np.clip(matrix[0] @ matrix[-1], -1, 1)
        ) if len(matrix) > 1 else None,
    })

    for j, vector in enumerate(matrix):

        segment_rows.append({
            "embedding_index": len(all_segments),
            "recording_id": rid,
            "segment_index": j,
            "word_offset": int(offsets[j]),
            "word_count": int(lengths[j]),
        })

        all_segments.append(vector)

centroids = np.asarray(
    centroids, dtype=np.float32
)

all_segments = np.asarray(
    all_segments, dtype=np.float32
)

with (DEST / "inventories/population.tsv").open() as population_file:
    expected_recordings = sum(1 for _ in population_file) - 1

assert centroids.shape == (expected_recordings, DIMENSIONS)
assert len(all_segments) == total_segments
assert len(segment_rows) == total_segments

np.save(
    DEST / "embeddings/recording-centroids.npy",
    centroids,
)

np.save(
    DEST / "embeddings/segment-embeddings.npy",
    all_segments,
)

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

write_tsv(
    DEST / "inventories/embedding-recordings.tsv",
    recording_rows,
)

write_tsv(
    DEST / "inventories/embedding-segments.tsv",
    segment_rows,
)

(DEST / "embeddings/configuration.json").write_text(
    json.dumps(
        configuration,
        indent=2,
    ) + "\n"
)

statistics = {
    "recordings": len(records),
    "segments": total_segments,
    "dimensions": DIMENSIONS,
    "computed_recordings": computed,
    "reused_recordings": reused,
    "elapsed_seconds": time.perf_counter() - start,
    "mean_segments_per_recording": (
        total_segments / len(records)
    ),
    "mean_semantic_dispersion": float(
        np.mean([
            r["semantic_dispersion"]
            for r in recording_rows
        ])
    ),
    "configuration_hash": configuration_hash,
}

(DEST / "results/embedding-statistics.json").write_text(
    json.dumps(
        statistics,
        indent=2,
    ) + "\n"
)

print()
print(json.dumps(statistics, indent=2))
