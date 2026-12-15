import csv
import hashlib
from pathlib import Path

from transcript_normalization import read_words


with open(
    "inventories/consolidated-transcript-candidates.tsv"
) as f:
    candidates = list(csv.DictReader(f, delimiter="\t"))

rows = []

for number, r in enumerate(candidates, 1):
    sha = r["blob_sha"]
    path = Path("blobs") / sha[:2] / sha

    print("\n" + "=" * 78)
    print(f"[{number}/{len(candidates)}]")
    print("Source:", r["source_path"])
    print("Blob:", sha)

    if not path.is_file():
        print("MISSING")
        continue

    raw = path.read_bytes()

    actual_sha = hashlib.sha1(
        f"blob {len(raw)}\0".encode() + raw
    ).hexdigest()

    assert actual_sha == sha, path

    words = read_words(path, ".txt")

    lh = hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

    print("Bytes:", len(raw))
    print("Normalized words:", len(words))
    print("Lexical hash:", lh)
    print("NUL bytes:", raw.count(b"\x00"))

    print("\nOPENING:")
    print(" ".join(words[:200]))

    print("\nENDING:")
    print(" ".join(words[-100:]))

    rows.append({
        "content_hash": sha,
        "lexical_sha256": lh,
        "repository": r["repository"],
        "source_path": r["source_path"],
        "filename": Path(r["source_path"]).name,
        "word_count": len(words),
        "size_bytes": len(raw),
        "nul_bytes": raw.count(b"\x00"),
        "integrity_status": "verified-git-blob",
    })

output = Path(
    "analysis/consolidated-transcript-inspection.tsv"
)

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(rows[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

print("\nSuccessfully inspected:", len(rows))
print("Missing:", len(candidates) - len(rows))
print("Output:", output)
