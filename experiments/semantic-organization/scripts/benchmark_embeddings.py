#!/usr/bin/env python3

import csv
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "experiments/semantic-organization"

with (DEST / "inventories/population.tsv").open(
    encoding="utf-8"
) as f:
    records = list(csv.DictReader(f, delimiter="\t"))

records.sort(key=lambda r: int(r["word_count"]))

record = records[len(records) // 2]

text = (ROOT / record["analytical_path"]).read_text(
    encoding="utf-8"
)

words = text.split()

def embed(inputs):
    payload = {
        "model": "nomic-embed-text",
        "input": [
            "search_document: " + text
            for text in inputs
        ],
        "truncate": False,
        "keep_alive": "30m",
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/embed",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    start = time.perf_counter()

    with urllib.request.urlopen(
        request, timeout=300
    ) as response:
        result = json.load(response)

    elapsed = time.perf_counter() - start

    return result, elapsed

print("BENCHMARK RECORDING")
print(record["title"])
print("Whitespace words:", len(words))
print()

print("Warming up model...")
embed(["Semantic embedding benchmark."])

print()
print("SEGMENT LENGTH BENCHMARK")

for size in (128, 256, 512, 768, 1024):

    segment = " ".join(words[:size])

    try:
        result, elapsed = embed([segment])

        print(
            f"words={size:4d} "
            f"tokens={result.get('prompt_eval_count', 0):5d} "
            f"dimensions={len(result['embeddings'][0])} "
            f"seconds={elapsed:.3f}",
            flush=True,
        )

    except Exception as exc:
        print(f"words={size}: ERROR {exc}")

print()
print("BATCH THROUGHPUT BENCHMARK")

segments = [
    " ".join(words[i:i + 512])
    for i in range(0, len(words), 512)
]

for batch_size in (1, 2, 4, 8, 16):

    batch = segments[:batch_size]

    try:
        result, elapsed = embed(batch)

        count = len(result["embeddings"])

        print(
            f"batch={count:2d} "
            f"seconds={elapsed:.3f} "
            f"segments_per_second={count / elapsed:.3f} "
            f"tokens={result.get('prompt_eval_count', 0)}",
            flush=True,
        )

    except Exception as exc:
        print(f"batch={batch_size}: ERROR {exc}")
