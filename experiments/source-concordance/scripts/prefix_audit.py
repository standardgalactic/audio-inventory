from pathlib import Path
import csv
import json
import urllib.request
import numpy as np

ROOT = Path.home() / "audio-inventory"
SEM = ROOT / "experiments/semantic-organization"
DEST = ROOT / "experiments/source-concordance"

BASE = (
    Path.home() / "corpus-engine"
    / "experiments/comprehensive-topic-geometry/embeddings"
    / "comprehensive-fulltext-geometry-v1/a57dfb4a3a984491/full"
)

MODEL = "nomic-embed-text:latest"
EXPECTED_DIGEST = (
    "0a109f422b47e3a30ba2b10eca18548e"
    "944e8a23073ee3f3e947efcf3c45e59f"
)

PREFIXES = [
    "search_document: ",
    "clustering: ",
    "search_query: ",
]

def request(endpoint, payload=None):
    data = None if payload is None else json.dumps(payload).encode()

    req = urllib.request.Request(
        "http://localhost:11434/api/" + endpoint,
        data=data,
        headers={"Content-Type": "application/json"},
    )

    with urllib.request.urlopen(req, timeout=300) as response:
        return json.load(response)

models = request("tags")["models"]

model = next(
    m for m in models
    if m["name"] == MODEL
)

assert model["digest"].removeprefix("sha256:") == EXPECTED_DIGEST

print("Verified model digest:", model["digest"])

def normalize(x):
    x = np.asarray(x, dtype=np.float64)
    return x / np.linalg.norm(x, axis=-1, keepdims=True)

def embed(texts, prefix):
    vectors = []

    for i in range(0, len(texts), 16):
        result = request("embed", {
            "model": MODEL,
            "input": [
                prefix + text
                for text in texts[i:i+16]
            ],
            "truncate": False,
            "options": {"num_ctx": 8192},
        })

        vectors.extend(result["embeddings"])

    return normalize(vectors)

with (SEM / "inventories/population.tsv").open() as f:
    population = list(csv.DictReader(f, delimiter="\t"))

population.sort(key=lambda r: r["recording_id"])

rng = np.random.default_rng(42)

indices = sorted(
    rng.choice(len(population), size=100, replace=False)
)

sample = [population[i] for i in indices]

texts = []

for r in sample:
    path = ROOT / r["analytical_path"]
    words = path.read_text().split()

    start = max(0, (len(words) - 256) // 2)
    texts.append(" ".join(words[start:start+256]))

with np.load(BASE / "manuscript-embeddings.npz") as z:
    M = normalize(z["normalized_mean"])

vectors = {}
rankings = {}

for prefix in PREFIXES:
    print("Embedding:", prefix, flush=True)

    X = embed(texts, prefix)
    vectors[prefix] = X

    scores = X @ M.T
    rankings[prefix] = np.argsort(-scores, axis=1)

reference = PREFIXES[0]
results = []

for prefix in PREFIXES[1:]:
    cosine = np.sum(
        vectors[reference] * vectors[prefix],
        axis=1
    )

    a = rankings[reference]
    b = rankings[prefix]

    overlap = np.array([
        len(set(x[:10]) & set(y[:10])) / 10
        for x, y in zip(a, b)
    ])

    result = {
        "reference_prefix": reference,
        "comparison_prefix": prefix,
        "sample_size": len(sample),
        "mean_same_text_cosine": float(cosine.mean()),
        "median_same_text_cosine": float(np.median(cosine)),
        "minimum_same_text_cosine": float(cosine.min()),
        "top_one_agreement": float(
            np.mean(a[:, 0] == b[:, 0])
        ),
        "mean_top_ten_overlap": float(overlap.mean()),
    }

    results.append(result)

    print(json.dumps(result, indent=2))

output = DEST / "results/prefix-audit.json"

output.write_text(json.dumps({
    "model": MODEL,
    "model_digest": EXPECTED_DIGEST,
    "sample_recording_ids": [
        r["recording_id"] for r in sample
    ],
    "sample_seed": 42,
    "maximum_passage_words": 256,
    "comparisons": results,
}, indent=2) + "\n")

print("Saved:", output)
