#!/usr/bin/env python3

import csv
import hashlib
from pathlib import Path

from transcript_normalization import read_words

with open(
    "inventories/consolidated-transcript-residuals.tsv",
    encoding="utf-8",
) as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

seen = set()
results = []

for row in sorted(
    rows,
    key=lambda r: int(r["size_bytes"]),
    reverse=True,
):
    sha = row["content_hash"]

    if sha in seen:
        continue

    seen.add(sha)

    path = Path(row["blob_path"])
    raw = path.read_bytes()

    actual = hashlib.sha1(
        f"blob {len(raw)}\0".encode() + raw
    ).hexdigest()

    assert actual == sha, path
    assert len(raw) == int(row["size_bytes"]), path

    words = read_words(path, ".txt")

    lexical = hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

    results.append({
        "content_hash": sha,
        "lexical_sha256": lexical,
        "repository": row["repository"],
        "source_path": row["source_path"],
        "filename": row["filename"],
        "word_count": len(words),
        "size_bytes": len(raw),
        "nul_bytes": raw.count(b"\0"),
        "integrity_status": "verified",
    })

    print("=" * 78)
    print(row["filename"])
    print("Blob:", sha)
    print("Lexical hash:", lexical)
    print("Bytes:", len(raw))
    print("Words:", len(words))
    print("NUL bytes:", raw.count(b"\0"))

    if len(raw) < 5000:
        print("\nCOMPLETE CONTENT:")
        print(repr(raw.decode("utf-8-sig", errors="replace")))
    else:
        print("\nOPENING:")
        print(" ".join(words[:150]))

        print("\nENDING:")
        print(" ".join(words[-80:]))

    print()

output = Path(
    "analysis/consolidated-residual-inspection.tsv"
)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

print("Verified distinct blobs:", len(results))
