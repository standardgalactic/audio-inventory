import csv
from pathlib import Path
from collections import Counter

root = Path.cwd()

def read_tsv(name):
    with (root / "inventories" / name).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))

originals = read_tsv("combined-chronological.tsv")
matches = read_tsv("derivative-matches.tsv")
local = read_tsv("memex-transcripts.tsv") + read_tsv("volsorium-transcripts.tsv")

original_index = {
    (r["host"], r["filename"]): r
    for r in originals
}

rows = []

def register(host, original, extension, provenance,
             repository, source_path, algorithm,
             digest, blob_path, model="", match_method=""):

    recording = original_index.get((host, original))

    if recording is None:
        print("Unknown original:", host, original)
        return

    blob = root / blob_path

    rows.append({
        "host": host,
        "original_filename": original,
        "chronology_time": recording["chronology_time"],
        "duration_seconds": recording["duration_seconds"],
        "extension": extension,
        "provenance": provenance,
        "repository": repository,
        "source_path": source_path,
        "hash_algorithm": algorithm,
        "content_hash": digest,
        "blob_path": str(blob_path),
        "blob_available": int(blob.is_file()),
        "size_bytes": blob.stat().st_size if blob.is_file() else "",
        "model": model,
        "match_method": match_method,
    })

for r in matches:
    if r["extension"].lower() not in {".txt", ".vtt", ".srt"}:
        continue

    digest = r["blob_sha"]

    register(
        r["host"],
        r["original_filename"],
        r["extension"],
        "github",
        r["repository"],
        r["path"],
        "git-sha1",
        digest,
        Path("blobs") / digest[:2] / digest,
        match_method=r["match_method"],
    )

for r in local:
    digest = r["sha256"]

    register(
        r["host"],
        r["original_filename"],
        r["extension"],
        r["provenance"],
        "",
        r["relative_path"],
        "sha256",
        digest,
        Path("blobs/local-sha256") / digest,
        model=r["model"],
        match_method="local-association",
    )

rows.sort(key=lambda r: (
    r["chronology_time"],
    r["host"],
    r["original_filename"],
    r["extension"],
    r["provenance"],
    r["source_path"],
))

fields = [
    "host",
    "original_filename",
    "chronology_time",
    "duration_seconds",
    "extension",
    "provenance",
    "repository",
    "source_path",
    "hash_algorithm",
    "content_hash",
    "blob_path",
    "blob_available",
    "size_bytes",
    "model",
    "match_method",
]

destination = root / "inventories/transcript-catalogue.tsv"

with destination.open("w") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

available = [r for r in rows if r["blob_available"]]

covered = {
    (r["host"], r["original_filename"])
    for r in available
}

print("Original recordings:", len(originals))
print("Transcript associations:", len(rows))
print("Available associations:", len(available))
print("Unavailable associations:", len(rows) - len(available))
print("Recordings with available transcripts:", len(covered))

print("\nAssociations by provenance:")
for k, v in Counter(r["provenance"] for r in rows).items():
    print(f"  {k}: {v}")

print("\nCoverage by host:")
for host in sorted({r["host"] for r in originals}):
    total = sum(r["host"] == host for r in originals)
    count = sum(h == host for h, _ in covered)
    print(f"  {host}: {count}/{total} ({100*count/total:.2f}%)")

print("\nRecordings without available transcripts:")
for key, r in original_index.items():
    if key not in covered:
        print(f"  {key[0]}\t{key[1]}")

print("\nWritten:", destination)
