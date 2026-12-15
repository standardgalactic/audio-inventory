import csv
import hashlib
import os
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from heapq import heappush, heapreplace

from transcript_normalization import read_words

import argparse

parser = argparse.ArgumentParser()

parser.add_argument(
    "--classifications",
    default="inventories/txt-only-classifications.tsv",
)

parser.add_argument(
    "--output-prefix",
    default="analysis/txt-only",
)

parser.add_argument(
    "--include-all",
    action="store_true",
)

args = parser.parse_args()



def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, rows):
    path = Path(path)
    if not rows:
        return

    temporary = path.with_suffix(".tmp")

    with temporary.open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0]), delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)
        f.flush()
        os.fsync(f.fileno())

    temporary.replace(path)


def lexical_hash(words):
    return hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()


def shingles(words):
    return {
        hash(tuple(words[i:i+5]))
        for i in range(len(words) - 4)
    }


def title_key(name):
    return "".join(
        c for c in Path(name).stem.casefold()
        if c.isalnum()
    )


def compare(a, b):
    sa = shingles(a)
    sb = shingles(b)

    common = len(sa & sb)
    containment = common / max(1, min(len(sa), len(sb)))
    jaccard = common / max(1, len(sa | sb))

    if a == b:
        matched = len(a)
    else:
        matcher = SequenceMatcher(None, a, b, autojunk=False)
        matched = sum(
            block.size
            for block in matcher.get_matching_blocks()
        )

    ratio = 2 * matched / (len(a) + len(b))
    ca = matched / len(a)
    cb = matched / len(b)

    if a == b:
        status = "exact-lexical-match"
    elif ratio >= 0.98:
        status = "near-identical"
    elif ratio >= 0.95:
        status = "minor-transcription-variation"
    elif max(ca, cb) >= 0.95:
        status = "probable-partial-transcript"
    elif ratio >= 0.90:
        status = "probable-common-recording"
    elif max(ca, cb) >= 0.70:
        status = "partial-or-related-review"
    else:
        status = "distinct-or-weak-match"

    return {
        "lexical_similarity": f"{ratio:.6f}",
        "candidate_coverage": f"{ca:.6f}",
        "reference_coverage": f"{cb:.6f}",
        "shingle_containment": f"{containment:.6f}",
        "shingle_jaccard": f"{jaccard:.6f}",
        "status": status,
    }


print("Locating stored blobs...", flush=True)

blob_locations = {}

for path in Path("blobs").rglob("*"):
    if path.is_file() and len(path.name) in (40, 64):
        blob_locations[path.name] = path

print("Located blobs:", len(blob_locations), flush=True)

primary = read_tsv("inventories/transcript-catalogue.tsv")
canonical = read_tsv("inventories/canonical-transcripts.tsv")
supplementary = read_tsv(
    "inventories/supplementary-cluster-members.tsv"
)
partials = read_tsv(
    "inventories/partial-transcript-associations.tsv"
)

candidates = [
    r for r in read_tsv(
        args.classifications
    )
    if args.include_all
    or r["presentation_type"] == "conversational-overview"
]

primary_ids = {
    (r["host"], r["original_filename"]): r["recording_id"]
    for r in canonical
}

preferred_clusters = {
    r["cluster_id"]: r["preferred_cluster_id"]
    for r in partials
}

references = defaultdict(set)
missing = []


def register(sha, extension, population, identity, filename, path=None):
    if path is None or not path.is_file():
        path = blob_locations.get(sha)

    if path is None:
        missing.append((population, filename, sha))
        return

    references[(str(path), extension)].add(
        (population, identity, filename, sha)
    )


for r in primary:
    identity = primary_ids.get(
        (r["host"], r["original_filename"])
    )

    if identity:
        register(
            r["content_hash"],
            r["extension"],
            "primary",
            identity,
            r["original_filename"],
            Path(r["blob_path"]),
        )


for r in supplementary:
    register(
        r["content_hash"],
        Path(r["filename"]).suffix.lower(),
        "supplementary",
        preferred_clusters.get(
            r["cluster_id"], r["cluster_id"]
        ),
        r["filename"],
    )


print("Reference blobs:", len(references), flush=True)
print("Missing associations:", len(missing), flush=True)
print("Candidates:", len(candidates), flush=True)

for row in missing[:20]:
    print("MISSING:", *row, sep="\t")


prepared = []

for r in candidates:
    path = blob_locations.get(r["content_hash"])
    assert path is not None, r

    words = read_words(path, ".txt")

    assert len(words) == int(r["word_count"]), r

    prepared.append({
        "row": r,
        "words": words,
        "shingles": shingles(words),
        "lexical_hash": lexical_hash(words),
    })


checkpoint_dir = Path("cache/txt-only-reconciliation")
checkpoint_dir.mkdir(parents=True, exist_ok=True)

# Invalidate checkpoints when input manifests or code change.
signature = hashlib.sha256()

for name in (
    "inventories/transcript-catalogue.tsv",
    "inventories/canonical-transcripts.tsv",
    "inventories/supplementary-cluster-members.tsv",
    "inventories/partial-transcript-associations.tsv",
    args.classifications,
    "scripts/transcript_normalization.py",
    "scripts/reconcile_txt_only_candidates.py",
):
    signature.update(Path(name).read_bytes())

signature.update(repr(sorted(references)).encode())
signature.update(repr(sorted(missing)).encode())

checkpoint_dir /= signature.hexdigest()[:20]
checkpoint_dir.mkdir(exist_ok=True)

results = []

for number, candidate in enumerate(prepared, 1):
    r = candidate["row"]
    sha = r["content_hash"]
    words = candidate["words"]
    cs = candidate["shingles"]

    checkpoint = checkpoint_dir / (sha + ".tsv")

    print(
        f"\n[{number}/{len(prepared)}] {r['filename']}",
        flush=True,
    )

    if checkpoint.exists():
        local = read_tsv(checkpoint)
        print("Restored completed checkpoint", flush=True)

    else:
        heap = []
        mandatory = set()
        key = title_key(r["filename"])

        for i, (refkey, associations) in enumerate(
            references.items(), 1
        ):
            path, extension = refkey
            rw = read_words(Path(path), extension)

            if len(rw) < 100:
                continue

            rs = shingles(rw)
            common = len(cs & rs)

            if rw == words or any(
                title_key(a[2]) == key
                for a in associations
            ):
                mandatory.add(refkey)

            if common:
                containment = common / max(
                    1, min(len(cs), len(rs))
                )

                score = (containment, common, refkey)

                if len(heap) < 12:
                    heappush(heap, score)
                elif score > heap[0]:
                    heapreplace(heap, score)

            if i % 500 == 0:
                print(
                    f"  Screened {i}/{len(references)}",
                    flush=True,
                )

        selected = mandatory | {x[2] for x in heap}

        print(
            "  Detailed alignments:", len(selected),
            flush=True,
        )

        local = []

        for refkey in sorted(selected):
            path, extension = refkey
            rw = read_words(Path(path), extension)
            metrics = compare(words, rw)

            for population, identity, filename, refsha in sorted(
                references[refkey]
            ):
                local.append({
                    "candidate_hash": sha,
                    "candidate_filename": r["filename"],
                    "candidate_words": len(words),
                    "reference_population": population,
                    "reference_identity": identity,
                    "reference_filename": filename,
                    "reference_hash": refsha,
                    "reference_lexical_hash": lexical_hash(rw),
                    "reference_words": len(rw),
                    **metrics,
                })

        write_tsv(checkpoint, local)

    results.extend(local)

    local.sort(
        key=lambda x: (
            max(
                float(x["candidate_coverage"]),
                float(x["reference_coverage"]),
            ),
            float(x["lexical_similarity"]),
        ),
        reverse=True,
    )

    seen = set()

    for match in local:
        identity = (
            match["reference_population"],
            match["reference_identity"],
        )

        if identity in seen:
            continue

        seen.add(identity)

        print(
            match["reference_population"],
            match["status"],
            match["lexical_similarity"],
            match["candidate_coverage"],
            match["reference_coverage"],
            match["reference_filename"],
            sep="\t",
            flush=True,
        )

        if len(seen) >= 3:
            break

    write_tsv(
        args.output_prefix + "-reference-reconciliation.tsv",
        results,
    )


print("\nComparing new candidates pairwise...", flush=True)

pairwise = []

for a, b in combinations(prepared, 2):
    metrics = compare(a["words"], b["words"])

    row = {
        "candidate_a": a["row"]["filename"],
        "candidate_b": b["row"]["filename"],
        "hash_a": a["row"]["content_hash"],
        "hash_b": b["row"]["content_hash"],
        "words_a": len(a["words"]),
        "words_b": len(b["words"]),
        **metrics,
    }

    pairwise.append(row)

    if row["status"] != "distinct-or-weak-match":
        print(
            row["candidate_a"],
            row["candidate_b"],
            row["status"],
            row["lexical_similarity"],
            row["candidate_coverage"],
            row["reference_coverage"],
            sep="\t",
            flush=True,
        )

write_tsv(
    args.output_prefix + "-pairwise-reconciliation.tsv",
    pairwise,
)

print("\nRECONCILIATION COMPLETE")
print("Reference comparison associations:", len(results))
print("Pairwise comparisons:", len(pairwise))
print("Missing reference associations:", len(missing))
