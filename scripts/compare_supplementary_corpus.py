import csv
import re
import html
import hashlib
import unicodedata

from pathlib import Path
from collections import defaultdict, Counter
from difflib import SequenceMatcher

def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def extract_text(text, extension):
    if extension in {".vtt", ".srt"}:
        passages = []

        for block in re.split(r"\n\s*\n", text):
            lines = block.splitlines()

            for i, line in enumerate(lines):
                if "-->" in line:
                    passages.extend(lines[i + 1:])
                    break

        text = "\n".join(passages)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)

    else:
        text = re.sub(
            r"\A---[ \t]*\n.*?\n---[ \t]*\n",
            "",
            text,
            count=1,
            flags=re.S,
        )

        text = re.sub(
            r"{%\s*(?:raw|endraw)\s*%}",
            "",
            text,
        )

    return text

def tokenize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.findall(r"\b\w+\b", text.casefold())

def lexical_hash(words):
    return hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

def shingles(words, n=5):
    return {
        hash(tuple(words[i:i+n]))
        for i in range(len(words) - n + 1)
    }

primary = read_tsv(
    "inventories/canonical-transcripts.tsv"
)

supplementary = read_tsv(
    "inventories/reverse-transcript-manifest.tsv"
)

classifications = {
    r["content_hash"]: r
    for r in read_tsv(
        "inventories/supplementary-classifications.tsv"
    )
}

print("Loading primary corpus...", flush=True)

documents = []
inverted = defaultdict(list)
exact_index = defaultdict(list)

for r in primary:
    path = Path(r["analytical_path"])

    words = tokenize(
        path.read_text(encoding="utf-8")
    )

    grams = shingles(words)
    digest = lexical_hash(words)
    index = len(documents)

    documents.append({
        "record": r,
        "words": words,
        "grams": grams,
    })

    exact_index[digest].append(index)

    for gram in grams:
        inverted[gram].append(index)

print("Primary documents:", len(documents))
print("Indexed shingles:", len(inverted))

# Discard very common shingles from candidate retrieval.
# Full shingle sets remain available for comparison.

inverted = {
    gram: indices
    for gram, indices in inverted.items()
    if len(indices) <= 25
}

print("Discriminative shingles:", len(inverted))

results = []
seen = set()
missing = 0
short = 0

for position, r in enumerate(supplementary, 1):
    digest = r["blob_sha"]
    extension = r["extension"].lower()

    if extension not in {".txt", ".vtt", ".srt"}:
        continue

    key = (r["normalized_stem"], digest)

    if key in seen:
        continue

    seen.add(key)

    path = Path("blobs") / digest[:2] / digest

    if not path.is_file():
        missing += 1
        continue

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )

    words = tokenize(
        extract_text(text, extension)
    )

    if len(words) < 100:
        short += 1
        continue

    lexhash = lexical_hash(words)
    grams = shingles(words)

    best_index = None
    best_ratio = 0.0
    best_containment = 0.0
    best_jaccard = 0.0

    if lexhash in exact_index:
        best_index = exact_index[lexhash][0]
        best_ratio = 1.0
        best_containment = 1.0
        best_jaccard = 1.0

    else:
        votes = Counter()

        for gram in grams:
            votes.update(inverted.get(gram, ()))

        best_score = (-1, -1)

        for index, _ in votes.most_common(8):
            candidate = documents[index]
            other = candidate["grams"]

            intersection = len(grams & other)
            smaller = min(len(grams), len(other))
            union = len(grams | other)

            containment = (
                intersection / smaller if smaller else 0
            )

            jaccard = (
                intersection / union if union else 0
            )

            if containment < 0.05:
                continue

            ratio = SequenceMatcher(
                None,
                words,
                candidate["words"],
                autojunk=False,
            ).ratio()

            score = (
                max(ratio, containment),
                ratio,
            )

            if score > best_score:
                best_score = score
                best_index = index
                best_ratio = ratio
                best_containment = containment
                best_jaccard = jaccard

    if best_ratio == 1.0:
        status = "exact-lexical-match"

    elif best_ratio >= 0.98:
        status = "near-identical-transcript"

    elif best_ratio >= 0.90:
        status = "probable-known-recording"

    elif best_ratio >= 0.50 or best_containment >= 0.70:
        status = "partial-or-related-recording"

    else:
        status = "potential-additional-recording"

    matched = (
        documents[best_index]["record"]
        if best_index is not None else {}
    )

    annotation = classifications.get(digest, {})

    result = {
        "normalized_stem": r["normalized_stem"],
        "filename": r["filename"],
        "repository": r["repository"],
        "source_path": r["path"],
        "extension": extension,
        "content_hash": digest,
        "word_count": len(words),
        "lexical_sha256": lexhash,
        "presentation_type": annotation.get(
            "presentation_type", "unclassified"
        ),
        "provenance_status": annotation.get(
            "provenance_status", "unresolved"
        ),
        "matched_recording_id": matched.get(
            "recording_id", ""
        ),
        "matched_original": matched.get(
            "original_filename", ""
        ),
        "lexical_similarity": f"{best_ratio:.6f}",
        "shingle_containment": f"{best_containment:.6f}",
        "shingle_jaccard": f"{best_jaccard:.6f}",
        "status": status,
    }

    results.append(result)

    print(
        f"[{position}/{len(supplementary)}]",
        status,
        f"{best_ratio:.3f}",
        r["filename"],
        flush=True,
    )

results.sort(
    key=lambda r: (
        r["status"],
        r["normalized_stem"],
        r["extension"],
        r["content_hash"],
    )
)

assert results, "No comparison results produced"

output = Path(
    "analysis/supplementary-primary-comparison.tsv"
)

with output.open("w", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
    )

    writer.writeheader()
    writer.writerows(results)

print("\nSUMMARY")
print("Primary documents:", len(documents))
print("Supplementary comparisons:", len(results))
print("Missing blobs:", missing)
print("Below minimum word count:", short)

for status, count in sorted(
    Counter(r["status"] for r in results).items()
):
    print(f"{count:5d}  {status}")

print("\nDISTINCT LEXICAL VARIANTS BY STATUS")

for status in sorted({r["status"] for r in results}):
    count = len({
        r["lexical_sha256"]
        for r in results
        if r["status"] == status
    })

    print(f"{count:5d}  {status}")

print("\nOutput:", output)
