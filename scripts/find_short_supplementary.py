import csv
import re
import hashlib
import unicodedata
from pathlib import Path

def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

rows = read_tsv(
    "inventories/reverse-transcript-manifest.tsv"
)

classification_path = Path(
    "inventories/supplementary-classifications.tsv"
)

classified = {}

if classification_path.exists():
    classified = {
        r["content_hash"]: r
        for r in read_tsv(classification_path)
    }

seen = set()
results = []
missing = set()

for r in rows:
    if r["extension"].lower() != ".txt":
        continue

    digest = r["blob_sha"]
    path = Path("blobs") / digest[:2] / digest

    if not path.is_file():
        missing.add(digest)
        continue

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    )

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

    words = re.findall(
        r"\b\w+\b",
        unicodedata.normalize("NFKC", text).casefold(),
    )

    if not 100 <= len(words) <= 2000:
        continue

    lexical_hash = hashlib.sha256(
        " ".join(words).encode()
    ).hexdigest()

    if lexical_hash in seen:
        continue

    seen.add(lexical_hash)

    annotation = classified.get(digest, {})

    results.append({
        "word_count": len(words),
        "repository": r["repository"],
        "filename": r["filename"],
        "content_hash": digest,
        "presentation_type": annotation.get(
            "presentation_type", "unclassified"
        ),
        "provenance_status": annotation.get(
            "provenance_status", "unresolved"
        ),
    })

results.sort(key=lambda r: r["word_count"])

fields = [
    "word_count",
    "repository",
    "filename",
    "content_hash",
    "presentation_type",
    "provenance_status",
]

with open(
    "analysis/short-supplementary-transcripts.tsv",
    "w",
    encoding="utf-8",
) as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

for r in results:
    print(
        f'{r["word_count"]:5d} words  '
        f'{r["presentation_type"]:20s}  '
        f'{r["filename"]}'
    )

print("\nShort transcript variants:", len(results))
print("Unavailable TXT blobs:", len(missing))
print("Already classified:", sum(
    r["presentation_type"] != "unclassified"
    for r in results
))
