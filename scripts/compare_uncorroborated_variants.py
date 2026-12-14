import csv
import re
import hashlib
import unicodedata
from pathlib import Path
from itertools import combinations
from collections import defaultdict, Counter
from difflib import SequenceMatcher

def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

review = read_tsv("analysis/canonical-review.tsv")
catalogue = read_tsv("inventories/transcript-catalogue.tsv")

targets = {
    (r["host"], r["original_filename"])
    for r in review
    if r["selection_status"] == "review-required"
}

def tokenize(text):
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

    text = unicodedata.normalize(
        "NFKC", text
    ).casefold()

    return re.findall(r"\b\w+\b", text)

groups = defaultdict(dict)

for r in catalogue:
    key = (r["host"], r["original_filename"])

    if key not in targets:
        continue

    if r["extension"] != ".txt":
        continue

    path = Path(r["blob_path"])

    if not path.is_file():
        continue

    words = tokenize(
        path.read_text(encoding="utf-8-sig")
    )

    if not words:
        continue

    digest = hashlib.sha256(
        " ".join(words).encode()
    ).hexdigest()

    if digest not in groups[key]:
        groups[key][digest] = {
            "words": words,
            "hash": r["content_hash"],
            "source": (
                r["repository"] + "/" + r["source_path"]
            ),
        }

results = []
summary = Counter()

for key, variants in sorted(groups.items()):
    host, filename = key
    candidates = list(variants.values())

    if len(candidates) < 2:
        continue

    scores = []

    for a, b in combinations(candidates, 2):
        similarity = SequenceMatcher(
            None,
            a["words"],
            b["words"],
            autojunk=False,
        ).ratio()

        length_ratio = (
            min(len(a["words"]), len(b["words"]))
            / max(len(a["words"]), len(b["words"]))
        )

        scores.append(similarity)

        results.append({
            "host": host,
            "original_filename": filename,
            "hash_a": a["hash"],
            "hash_b": b["hash"],
            "words_a": len(a["words"]),
            "words_b": len(b["words"]),
            "length_ratio": round(length_ratio, 6),
            "lexical_similarity": round(similarity, 6),
            "source_a": a["source"],
            "source_b": b["source"],
        })

    minimum = min(scores)

    if minimum >= 0.99:
        status = "near-identical"
    elif minimum >= 0.95:
        status = "minor-variation"
    elif minimum >= 0.80:
        status = "substantial-variation"
    else:
        status = "possible-collision-or-truncation"

    summary[status] += 1

    print(
        f"{minimum:.4f}  "
        f"{len(candidates)} variants  "
        f"{status:32s}  "
        f"{filename}"
    )

results.sort(key=lambda r: r["lexical_similarity"])

if results:
    with open(
        "analysis/uncorroborated-variant-comparison.tsv",
        "w",
        encoding="utf-8",
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(results[0]),
            delimiter="\t",
        )

        writer.writeheader()
        writer.writerows(results)

print("\nSUMMARY")
print("Recordings examined:", sum(summary.values()))
print("Pairwise comparisons:", len(results))

for status, count in sorted(summary.items()):
    print(f"{status}: {count}")
