#!/usr/bin/env python3

import csv
import re
import html
from pathlib import Path

root = Path(".")

def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

rows = read_tsv(
    root / "analysis/supplementary-primary-comparison.tsv"
)

annotations = {
    r["content_hash"]: r
    for r in read_tsv(
        root / "inventories/supplementary-classifications.tsv"
    )
}

def extract_text(raw, extension):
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

    return re.sub(r"\s+", " ", raw).strip()

groups = {}

for r in rows:
    if r["status"] != "potential-additional-recording":
        continue

    annotation = annotations.get(r["content_hash"], {})
    presentation = annotation.get(
        "presentation_type",
        r.get("presentation_type", "unclassified")
    )

    if presentation not in {"", "unclassified"}:
        continue

    groups.setdefault(r["lexical_sha256"], []).append(r)

count = 0
missing = 0

for variants in sorted(
    groups.values(),
    key=lambda v: -int(v[0]["word_count"])
):
    variants.sort(
        key=lambda r: (
            r["extension"].lower().lstrip(".") != "txt",
            r["repository"],
            r["source_path"],
        )
    )

    r = variants[0]
    sha = r["content_hash"]
    path = root / "blobs" / sha[:2] / sha

    if not path.exists():
        missing += 1
        continue

    data = path.read_bytes()

    try:
        raw = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            raw = data.decode("cp1252")
            encoding = "cp1252"
        except UnicodeDecodeError:
            raw = data.decode("latin-1")
            encoding = "latin-1"

        print(
            f"Encoding fallback ({encoding}): {r['filename']}",
            file=__import__("sys").stderr,
        )

    text = extract_text(raw, r["extension"])
    opening = " ".join(text.split()[:300])

    count += 1

    print("=" * 78)
    print(f"RECORD {count}")
    print(f"Title: {r['filename']}")
    print(f"Repository: {r['repository']}")
    print(f"Path: {r['source_path']}")
    print(f"Words: {r['word_count']}")
    print(f"Hash: {sha}")
    print(f"Equivalent associations: {len(variants)}")
    print()
    print(opening)
    print()

print("=" * 78)
print(f"Distinct unclassified transcripts inspected: {count}")
print(f"Unavailable blobs: {missing}")
