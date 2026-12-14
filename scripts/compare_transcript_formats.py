import csv
import re
import hashlib
import unicodedata
from pathlib import Path
from collections import defaultdict, Counter
from difflib import SequenceMatcher
from html import unescape

root = Path.cwd()

with (root / "inventories/transcript-catalogue.tsv").open() as f:
    catalogue = list(csv.DictReader(f, delimiter="\t"))

groups = defaultdict(list)
cache = {}

def extract_text(path, extension):
    key = (path, extension)

    if key in cache:
        return cache[key]

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )

    if extension in {".vtt", ".srt"}:
        blocks = re.split(r"\n\s*\n", text)
        spoken = []

        for block in blocks:
            lines = block.splitlines()

            if not lines:
                continue

            if lines[0].strip().startswith(
                ("WEBVTT", "NOTE", "STYLE", "REGION")
            ):
                continue

            timing = next(
                (i for i, line in enumerate(lines)
                 if "-->" in line),
                None,
            )

            if timing is not None:
                spoken.extend(lines[timing + 1:])

        text = " ".join(spoken)
        text = re.sub(r"<[^>]+>", "", text)
        text = unescape(text)

    else:
        # Remove optional YAML front matter.
        text = re.sub(
            r"\A---\s*\n.*?\n---\s*\n",
            "",
            text,
            count=1,
            flags=re.S,
        )

        # Remove Jekyll raw wrappers.
        text = re.sub(
            r"{%\s*(?:raw|endraw)\s*%}",
            "",
            text,
        )

    text = unicodedata.normalize("NFKC", text)
    text = text.casefold()

    words = re.findall(r"\b\w+\b", text)

    digest = hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

    result = (words, digest)
    cache[key] = result

    return result

for row in catalogue:
    ext = row["extension"].lower()

    if ext not in {".txt", ".vtt", ".srt"}:
        continue

    path = root / row["blob_path"]

    if not path.is_file():
        continue

    words, digest = extract_text(path, ext)

    groups[
        (row["host"], row["original_filename"])
    ].append({
        **row,
        "words": words,
        "lexical_hash": digest,
    })

def unique_variants(rows):
    variants = {}

    for row in rows:
        key = (
            row["extension"],
            row["lexical_hash"],
        )
        variants.setdefault(key, row)

    return list(variants.values())

def repeated_ngram_fraction(words, n=12):
    if len(words) < n:
        return 0.0

    counts = Counter(
        tuple(words[i:i+n])
        for i in range(len(words) - n + 1)
    )

    repeated = sum(
        count - 1
        for count in counts.values()
        if count > 1
    )

    return repeated / (len(words) - n + 1)

results = []

for (host, original), rows in groups.items():
    variants = unique_variants(rows)

    txt = [
        r for r in variants
        if r["extension"] == ".txt"
    ]

    timed = [
        r for r in variants
        if r["extension"] in {".vtt", ".srt"}
        and r["words"]
    ]

    for t in txt:
        best = None
        best_score = -1

        for v in timed:
            if t["lexical_hash"] == v["lexical_hash"]:
                score = 1.0
            else:
                score = SequenceMatcher(
                    None,
                    t["words"],
                    v["words"],
                    autojunk=False,
                ).ratio()

            if score > best_score:
                best_score = score
                best = v

            if score == 1.0:
                break

        results.append({
            "host": host,
            "original_filename": original,
            "chronology_time": t["chronology_time"],
            "txt_blob": t["blob_path"],
            "txt_source": t["source_path"],
            "txt_words": len(t["words"]),
            "txt_repetition": round(
                repeated_ngram_fraction(t["words"]), 6
            ),
            "best_timed_blob": best["blob_path"] if best else "",
            "best_timed_source": best["source_path"] if best else "",
            "timed_words": len(best["words"]) if best else "",
            "lexical_similarity": round(best_score, 6)
                if best else "",
            "exact_lexical_match": int(best_score == 1.0),
        })

results.sort(key=lambda r: (
    r["chronology_time"],
    r["host"],
    r["original_filename"],
    r["txt_blob"],
))

destination = root / "analysis/transcript-format-comparison.tsv"

with destination.open("w") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(results[0]),
        delimiter="\t",
    )
    writer.writeheader()
    writer.writerows(results)

comparable = [
    r for r in results
    if r["lexical_similarity"] != ""
]

print("Distinct lexical TXT variants:", len(results))
print("Variants with timed counterparts:", len(comparable))

print("\nLexical similarity distribution:")

for threshold in (1.0, 0.99, 0.95, 0.90, 0.75, 0.50):
    count = sum(
        r["lexical_similarity"] >= threshold
        for r in comparable
    )
    print(f"  >= {threshold:.2f}: {count}")

print("\nHighest repetition fractions:")

for r in sorted(
    results,
    key=lambda r: r["txt_repetition"],
    reverse=True,
)[:20]:
    print(
        f'{100*r["txt_repetition"]:7.2f}%  '
        f'{r["txt_words"]:7d} words  '
        f'{r["original_filename"]}'
    )

print("\nLowest lexical agreement:")

for r in sorted(
    comparable,
    key=lambda r: r["lexical_similarity"],
)[:20]:
    print(
        f'{r["lexical_similarity"]:7.4f}  '
        f'{r["txt_words"]:7d} / '
        f'{r["timed_words"]:7d} words  '
        f'{r["original_filename"]}'
    )

print("\nWritten:", destination)
