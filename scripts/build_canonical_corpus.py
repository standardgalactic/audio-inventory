import csv
import hashlib
import re
import unicodedata
from pathlib import Path
from collections import defaultdict, Counter

root = Path.cwd()
inventories = root / "inventories"
analysis = root / "analysis"

def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def write_tsv(path, rows):
    with path.open("w", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0]),
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(rows)

originals = read_tsv(
    inventories / "combined-chronological.tsv"
)

catalogue = read_tsv(
    inventories / "transcript-catalogue.tsv"
)

comparisons = read_tsv(
    analysis / "transcript-format-comparison.tsv"
)

overrides = {
    r["original_filename"]: r
    for r in read_tsv(
        inventories / "canonical-overrides.tsv"
    )
}

classifications = {
    r["content_hash"]: r["document_type"]
    for r in read_tsv(
        inventories / "transcript-classifications.tsv"
    )
}

comparison_index = {
    (
        r["host"],
        r["original_filename"],
        r["txt_blob"],
    ): r
    for r in comparisons
}

def clean_text(text):
    # Remove website metadata without altering dialogue.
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

    text = unicodedata.normalize("NFC", text)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = "\n".join(
        line.rstrip() for line in text.splitlines()
    )

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()

def lexical_hash(text):
    normalized = unicodedata.normalize(
        "NFKC", text
    ).casefold()

    words = re.findall(r"\b\w+\b", normalized)

    return hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

groups = defaultdict(list)
excluded = Counter()

for r in catalogue:
    if r["extension"].lower() != ".txt":
        continue

    document_type = classifications.get(
        r["content_hash"], "unclassified"
    )

    if document_type not in {
        "audio-transcript",
        "unclassified",
    }:
        excluded[document_type] += 1
        continue

    path = root / r["blob_path"]

    if not path.is_file():
        excluded["missing-blob"] += 1
        continue

    data = path.read_bytes()

    if r["hash_algorithm"] == "git-sha1":
        digest = hashlib.sha1(
            f"blob {len(data)}\0".encode() + data
        ).hexdigest()
    elif r["hash_algorithm"] == "sha256":
        digest = hashlib.sha256(data).hexdigest()
    else:
        raise RuntimeError(
            f"Unknown hash algorithm: {r['hash_algorithm']}"
        )

    if digest != r["content_hash"]:
        raise RuntimeError(f"Corrupt blob: {path}")

    text = clean_text(
        data.decode("utf-8-sig", errors="strict")
    )

    words = re.findall(r"\b\w+\b", text)

    if not words:
        excluded["empty-transcript"] += 1
        continue

    key = (r["host"], r["original_filename"])

    comparison = comparison_index.get(
        (*key, r["blob_path"]), {}
    )

    similarity = comparison.get(
        "lexical_similarity", ""
    )

    groups[key].append({
        **r,
        "text": text,
        "words": len(words),
        "lexical_hash": lexical_hash(text),
        "similarity": (
            float(similarity)
            if similarity != ""
            else None
        ),
        "repetition": float(
            comparison.get("txt_repetition", 0)
        ),
        "timed_blob": comparison.get(
            "best_timed_blob", ""
        ),
    })

# Propagate comparison results to lexically equivalent
# copies that were collapsed during the comparison audit.
for candidates in groups.values():
    evidence = {}

    for r in candidates:
        if r["similarity"] is None:
            continue

        key = r["lexical_hash"]

        if (
            key not in evidence
            or r["similarity"] > evidence[key]["similarity"]
        ):
            evidence[key] = r

    for r in candidates:
        if r["similarity"] is None:
            e = evidence.get(r["lexical_hash"])

            if e:
                r["similarity"] = e["similarity"]
                r["repetition"] = e["repetition"]
                r["timed_blob"] = e["timed_blob"]

# Incorporate direct textual corroboration.
pairwise_path = analysis / "uncorroborated-variant-comparison.tsv"
pairwise_evidence = defaultdict(list)

if pairwise_path.is_file():
    for r in read_tsv(pairwise_path):
        key = (r["host"], r["original_filename"])
        pairwise_evidence[key].append(
            float(r["lexical_similarity"])
        )

def ranking(r):
    similarity = r["similarity"]

    # Prefer corroborated variants, then stronger
    # agreement, lower repetition, and stable provenance.
    return (
        -(similarity is not None),
        -(similarity if similarity is not None else 0),
        r["repetition"],
        r["repository"] == "standardgalactic/flyxion-corpus",
        r["repository"],
        r["source_path"],
        r["content_hash"],
    )

results = []
missing = []
review = []
used_overrides = set()

for original in originals:
    host = original["host"]
    filename = original["filename"]

    key = (host, filename)
    candidates = groups.get(key, [])

    if not candidates:
        missing.append(key)
        continue

    variants = {
        r["lexical_hash"] for r in candidates
    }

    override = overrides.get(filename)

    if override:
        matching = [
            r for r in candidates
            if r["content_hash"] == override["content_hash"]
        ]

        if not matching:
            raise RuntimeError(
                f"Override not found: {filename}"
            )

        selected = sorted(matching, key=ranking)[0]

        reason = override["selection_reason"]
        status = "manual-selection"
        used_overrides.add(filename)

    else:
        selected = sorted(candidates, key=ranking)[0]
        similarity = selected["similarity"]

        if len(variants) == 1:
            reason = "single-lexical-variant"

        elif similarity is not None:
            reason = "maximum-cross-format-agreement"

        else:
            reason = "deterministic-provisional-selection"

        if similarity is None:
            status = (
                "uncorroborated"
                if len(variants) == 1
                else "review-required"
            )

        elif similarity >= 0.99:
            status = "high-cross-format-agreement"

        elif similarity >= 0.95:
            status = "moderate-cross-format-agreement"

        else:
            status = "review-required"

    pairwise_scores = pairwise_evidence.get(key, [])
    pairwise_minimum = (
        min(pairwise_scores) if pairwise_scores else None
    )

    if status == "review-required" and similarity is None:
        if pairwise_minimum is not None:
            if pairwise_minimum >= 0.99:
                status = "near-identical-textual-variants"
                reason = "direct-textual-corroboration"
            elif pairwise_minimum >= 0.95:
                status = "minor-textual-variation"
                reason = "direct-textual-corroboration"

    duration = float(
        original["duration_seconds"] or 0
    )

    recording_id = hashlib.sha256(
        f"{host}\0{filename}".encode("utf-8")
    ).hexdigest()[:24]

    analytical_text = selected["text"] + "\n"

    analytical_hash = hashlib.sha256(
        analytical_text.encode("utf-8")
    ).hexdigest()

    result = {
        "recording_id": recording_id,
        "host": host,
        "original_filename": filename,
        "chronology_time": original["chronology_time"],
        "chronology_source": original["chronology_source"],
        "duration_seconds": duration,
        "repository": selected["repository"],
        "source_path": selected["source_path"],
        "provenance": selected["provenance"],
        "model": selected["model"],
        "hash_algorithm": selected["hash_algorithm"],
        "content_hash": selected["content_hash"],
        "blob_path": selected["blob_path"],
        "lexical_sha256": selected["lexical_hash"],
        "analytical_sha256": analytical_hash,
        "analytical_path": (
            f"corpus/text/{recording_id}.txt"
        ),
        "word_count": selected["words"],
        "words_per_minute": (
            round(selected["words"] * 60 / duration, 2)
            if duration else ""
        ),
        "lexical_variants": len(variants),
        "lexical_similarity": (
            selected["similarity"]
            if selected["similarity"] is not None
            else ""
        ),
        "best_timed_blob": selected["timed_blob"],
        "minimum_pairwise_similarity": (
            pairwise_minimum
            if pairwise_minimum is not None
            else ""
        ),
        "selection_reason": reason,
        "selection_status": status,
    }

    results.append((result, analytical_text))

    if status in {
        "review-required",
        "uncorroborated",
    }:
        review.append(result)

unused = set(overrides) - used_overrides

if unused:
    raise RuntimeError(f"Unused overrides: {sorted(unused)}")

if missing:
    for host, filename in missing:
        print("MISSING:", host, filename)

    raise RuntimeError(
        f"{len(missing)} recordings lack canonical candidates"
    )

if len(results) != len(originals):
    raise RuntimeError("Incomplete canonical inventory")

ids = [r["recording_id"] for r, _ in results]

if len(ids) != len(set(ids)):
    raise RuntimeError("Duplicate recording identifiers")

results.sort(key=lambda item: (
    item[0]["chronology_time"],
    item[0]["host"],
    item[0]["original_filename"],
))

text_dir = root / "corpus/text"
text_dir.mkdir(parents=True, exist_ok=True)

for r, text in results:
    path = root / r["analytical_path"]
    path.write_bytes(text.encode("utf-8"))

rows = [r for r, _ in results]

write_tsv(
    inventories / "canonical-transcripts.tsv",
    rows,
)

if review:
    write_tsv(
        analysis / "canonical-review.tsv",
        review,
    )
else:
    (analysis / "canonical-review.tsv").unlink(
        missing_ok=True
    )

print("Primary recordings:", len(originals))
print("Canonical transcripts:", len(rows))
print("Manual overrides:", len(used_overrides))
print("Total words:", f'{sum(r["word_count"] for r in rows):,}')
print("Total audio hours:", round(
    sum(r["duration_seconds"] for r in rows) / 3600,
    2,
))

print("\nSelection status:")

for status, count in sorted(Counter(
    r["selection_status"] for r in rows
).items()):
    print(f"  {status}: {count}")

print("\nExcluded candidate associations:")

for reason, count in sorted(excluded.items()):
    print(f"  {reason}: {count}")

print("\nCanonical inventory:")
print(inventories / "canonical-transcripts.tsv")

print("\nAnalytical corpus:")
print(text_dir)

print("\nRecordings requiring review:", len(review))
