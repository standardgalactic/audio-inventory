import csv
from pathlib import Path
from collections import defaultdict, Counter

def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

reverse = read_tsv("inventories/reverse-inventory.tsv")
media = read_tsv("inventories/github-media.tsv")

index = {
    (r["repository"], r["path"]): r
    for r in media
}

eligible = {
    "audio-and-timed-transcript",
    "audio-and-plain-transcript",
    "timed-transcript-only",
}

groups = defaultdict(list)

for r in reverse:
    if r["status"] in eligible:
        groups[r["normalized_stem"]].append(r)

results = []
manifest = []
statistics = Counter()

for stem, rows in sorted(groups.items()):
    audio = {}
    transcripts = {}

    for r in rows:
        repository = r["repository"]

        for field, destination in (
            ("audio_paths", audio),
            ("transcript_paths", transcripts),
        ):
            for path in r[field].split(" | "):
                if not path:
                    continue

                item = index.get((repository, path))

                if not item:
                    continue

                destination.setdefault(
                    item["blob_sha"], item
                )

    timed = {
        h: r for h, r in transcripts.items()
        if r["extension"].lower() in {".vtt", ".srt"}
    }

    plain = {
        h: r for h, r in transcripts.items()
        if r["extension"].lower() == ".txt"
    }

    if audio and timed:
        status = "audio-and-timed-transcript"
    elif audio and plain:
        status = "audio-and-plain-transcript"
    else:
        status = "timed-transcript-only"

    statistics[status] += 1

    representative = next(iter(audio.values()), None)

    if representative is None:
        representative = next(iter(transcripts.values()))

    results.append({
        "normalized_stem": stem,
        "representative_filename": representative["filename"],
        "publication_groups": len(rows),
        "repositories": len({
            r["repository"] for r in rows
        }),
        "distinct_audio_blobs": len(audio),
        "distinct_txt_blobs": len(plain),
        "distinct_timed_blobs": len(timed),
        "status": status,
        "repository_names": " | ".join(sorted({
            r["repository"] for r in rows
        })),
    })

    for item in transcripts.values():
        manifest.append({
            "normalized_stem": stem,
            **item,
        })

priority = {
    "audio-and-timed-transcript": 0,
    "audio-and-plain-transcript": 1,
    "timed-transcript-only": 2,
}

results.sort(key=lambda r: (
    priority[r["status"]],
    r["normalized_stem"],
))

def write_tsv(path, rows):
    if not rows:
        return

    with open(path, "w", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0]),
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(rows)

write_tsv(
    "inventories/reverse-title-groups.tsv",
    results,
)

write_tsv(
    "inventories/reverse-transcript-manifest.tsv",
    manifest,
)

unique = {
    r["blob_sha"]: r for r in manifest
}

missing = []

for digest, r in unique.items():
    path = Path("blobs") / digest[:2] / digest

    if not path.is_file():
        missing.append({
            "repository": r["repository"],
            "source_path": r["path"],
            "content_hash": digest,
            "blob_path": str(path),
        })

write_tsv(
    "inventories/reverse-missing-blobs.tsv",
    missing,
)

print("Distinct normalized titles:", len(results))

print("\nTITLE CLASSIFICATION")

for status, count in sorted(statistics.items()):
    print(f"{status}: {count}")

print("\nTRANSCRIPT RECOVERY")

print("Transcript associations:", len(manifest))
print("Distinct transcript blobs:", len(unique))
print("Already available:", len(unique) - len(missing))
print("Missing transcript blobs:", len(missing))

print("\nHIGH-PRIORITY TITLES")

for r in results:
    if r["status"] == "audio-and-timed-transcript":
        print(
            f'{r["distinct_audio_blobs"]:2d} audio blobs  '
            f'{r["distinct_txt_blobs"]:2d} TXT  '
            f'{r["distinct_timed_blobs"]:2d} timed  '
            f'{r["representative_filename"]}'
        )
