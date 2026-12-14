#!/usr/bin/env python3

import csv
import re
import html
import hashlib
import unicodedata

from pathlib import Path
from itertools import combinations
from collections import defaultdict, Counter
from difflib import SequenceMatcher

source = Path("analysis/supplementary-primary-comparison.tsv")
output = Path("analysis/supplementary-variant-comparison.tsv")

with source.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)

for r in rows:
    if r["status"] == "potential-additional-recording":
        groups[r["lexical_sha256"]].append(r)


def extract_words(raw, extension):
    if extension.lower().lstrip(".") in {"srt", "vtt"}:
        parts = []

        for block in re.split(r"\n\s*\n", raw):
            lines = block.splitlines()

            for i, line in enumerate(lines):
                if "-->" in line:
                    parts.extend(lines[i + 1:])
                    break

        raw = " ".join(parts)
        raw = html.unescape(re.sub(r"<[^>]+>", "", raw))

    else:
        raw = re.sub(
            r"\A---\s*\n.*?\n---\s*\n",
            "",
            raw,
            flags=re.S,
        )

        raw = raw.replace("{% raw %}", "")
        raw = raw.replace("{% endraw %}", "")

    raw = unicodedata.normalize("NFKC", raw).casefold()

    return re.findall(r"\b\w+\b", raw)


def decode_blob(path):
    data = path.read_bytes()

    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError(f"Unable to decode {path}")


def shingles(words, n=5):
    return {
        hash(tuple(words[i:i+n]))
        for i in range(len(words) - n + 1)
    }


documents = []
missing = []
mismatches = []

print("Loading supplementary lexical variants...")

for lexical, variants in sorted(groups.items()):
    variants.sort(
        key=lambda r: (
            r["extension"].lower().lstrip(".") != "txt",
            r["repository"],
            r["source_path"],
        )
    )

    r = variants[0]
    sha = r["content_hash"]
    path = Path("blobs") / sha[:2] / sha

    if not path.exists():
        missing.append(r["filename"])
        continue

    words = extract_words(
        decode_blob(path),
        r["extension"],
    )

    calculated = hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

    if calculated != lexical:
        mismatches.append(r["filename"])

    documents.append({
        "filename": r["filename"],
        "lexical_hash": lexical,
        "words": words,
        "shingles": shingles(words),
        "titles": {
            v["normalized_stem"] for v in variants
        },
    })

print("Loaded lexical variants:", len(documents))
print("Unavailable blobs:", len(missing))
print("Normalization discrepancies:", len(mismatches))

for name in mismatches:
    print("NORMALIZATION:", name)

print("\nExact lexical equivalences across titles:")

exact_cross_title = 0

for d in documents:
    if len(d["titles"]) > 1:
        exact_cross_title += 1
        print("  " + " | ".join(sorted(d["titles"])))

print("Exact cross-title groups:", exact_cross_title)

fields = [
    "filename_a",
    "filename_b",
    "lexical_hash_a",
    "lexical_hash_b",
    "words_a",
    "words_b",
    "same_title",
    "length_ratio",
    "lexical_similarity",
    "shingle_containment",
    "status",
]

results = []
counts = Counter()

total = len(documents) * (len(documents) - 1) // 2
examined = 0
compared = 0

print(f"\nScreening {total:,} document pairs...")

for a, b in combinations(documents, 2):
    examined += 1

    if examined % 5000 == 0:
        print(f"Screened {examined:,}/{total:,}")

    same_title = bool(a["titles"] & b["titles"])

    sa = a["shingles"]
    sb = b["shingles"]

    denominator = min(len(sa), len(sb))

    containment = (
        len(sa & sb) / denominator
        if denominator else 0.0
    )

    if containment < 0.15 and not same_title:
        continue

    wa = a["words"]
    wb = b["words"]

    if not wa or not wb:
        continue

    length_ratio = min(len(wa), len(wb)) / max(
        len(wa), len(wb)
    )

    similarity = SequenceMatcher(
        None, wa, wb, autojunk=False
    ).ratio()

    compared += 1

    if similarity >= 0.98:
        status = "near-identical-transcript"
    elif similarity >= 0.95:
        status = "minor-transcription-variation"
    elif similarity >= 0.90:
        status = "probable-common-recording"
    elif containment >= 0.70:
        status = "possible-partial-transcript"
    elif same_title:
        status = "same-title-review"
    else:
        status = "related-content"

    counts[status] += 1

    results.append({
        "filename_a": a["filename"],
        "filename_b": b["filename"],
        "lexical_hash_a": a["lexical_hash"],
        "lexical_hash_b": b["lexical_hash"],
        "words_a": len(wa),
        "words_b": len(wb),
        "same_title": int(same_title),
        "length_ratio": f"{length_ratio:.6f}",
        "lexical_similarity": f"{similarity:.6f}",
        "shingle_containment": f"{containment:.6f}",
        "status": status,
    })

results.sort(
    key=lambda r: -float(r["lexical_similarity"])
)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fields, delimiter="\t")
    writer.writeheader()
    writer.writerows(results)

print("\nSUPPLEMENTARY VARIANT STATISTICS")
print("=" * 72)
print("Distinct lexical variants:", len(documents))
print("Pairs screened:", examined)
print("Full sequence comparisons:", compared)
print("Unavailable blobs:", len(missing))
print("Normalization discrepancies:", len(mismatches))

for status, count in counts.most_common():
    print(f"{count:5d}  {status}")

print("\nCROSS-TITLE RECORDING CANDIDATES")
print("=" * 72)

for r in results:
    if (
        not r["same_title"]
        and float(r["lexical_similarity"]) >= 0.90
    ):
        print(
            f"{r['lexical_similarity']}  "
            f"{r['filename_a']}  <=>  "
            f"{r['filename_b']}"
        )

print("\nSAME-TITLE VARIANTS REQUIRING REVIEW")
print("=" * 72)

for r in results:
    if (
        r["same_title"]
        and float(r["lexical_similarity"]) < 0.95
    ):
        print(
            f"{r['lexical_similarity']}  "
            f"containment={r['shingle_containment']}  "
            f"{r['words_a']}/{r['words_b']} words  "
            f"{r['filename_a']}  <=>  "
            f"{r['filename_b']}"
        )

print("\nOutput:", output)
