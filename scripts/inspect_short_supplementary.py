import csv
import re
from pathlib import Path
from collections import defaultdict

def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

rows = read_tsv(
    "analysis/short-supplementary-transcripts.tsv"
)

manifest = read_tsv(
    "inventories/reverse-transcript-manifest.tsv"
)

locations = defaultdict(set)

for r in manifest:
    locations[r["blob_sha"]].add(
        r["repository"] + "/" + r["path"]
    )

for i, r in enumerate(rows, 1):
    digest = r["content_hash"]
    path = Path("blobs") / digest[:2] / digest

    if not path.is_file():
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
    ).strip()

    print("\n" + "=" * 72)
    print(f'[{i}/{len(rows)}] {r["filename"]}')
    print("Words:", r["word_count"])
    print("Hash:", digest)
    print("Format:", r["presentation_type"])
    print("Provenance:", r["provenance_status"])

    print("Publication locations:")

    for location in sorted(locations[digest]):
        print(" ", location)

    if len(text) <= 1400:
        print("\nTEXT:")
        print(text)
    else:
        print("\nOPENING:")
        print(text[:900])
        print("\nCLOSING:")
        print(text[-450:])

print("\n" + "=" * 72)
print("Inspection complete.")
