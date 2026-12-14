import csv
import re
import unicodedata
from pathlib import Path
from collections import Counter

def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def normalize(filename):
    stem = Path(filename).stem
    stem = re.sub(r"\s*\(\d+\)$", "", stem)
    stem = unicodedata.normalize("NFKC", stem).casefold()
    stem = stem.replace("judgement", "judgment")

    return "".join(
        c for c in stem
        if c.isalnum()
        or unicodedata.category(c).startswith("M")
    )

originals = read_tsv(
    "inventories/combined-chronological.tsv"
)

catalogue = read_tsv(
    "inventories/transcript-catalogue.tsv"
)

media = read_tsv(
    "inventories/github-media.tsv"
)

known_names = {
    normalize(r["filename"])
    for r in originals
}

known_hashes = {
    r["content_hash"]
    for r in catalogue
    if r["hash_algorithm"] == "git-sha1"
}

audio_extensions = {
    ".mp3", ".m4a", ".wav", ".ogg", ".opus"
}

transcript_extensions = {
    ".txt", ".vtt", ".srt"
}

# Group files by repository, directory and normalized stem.
groups = {}

for r in media:
    path = Path(r["path"])
    extension = r["extension"].lower()

    if extension not in (
        audio_extensions | transcript_extensions
    ):
        continue

    key = (
        r["repository"],
        str(path.parent),
        normalize(path.name),
    )

    groups.setdefault(key, []).append(r)

results = []
statistics = Counter()

for key, rows in sorted(groups.items()):
    repository, directory, stem = key

    audio = [
        r for r in rows
        if r["extension"].lower() in audio_extensions
    ]

    transcripts = [
        r for r in rows
        if r["extension"].lower() in transcript_extensions
        and int(r["size_bytes"] or 0) > 0
    ]

    if not transcripts:
        continue

    if stem in known_names:
        statistics["known-title-groups"] += 1
        continue

    novel = [
        r for r in transcripts
        if r["blob_sha"] not in known_hashes
    ]

    if not novel:
        statistics["known-content-groups"] += 1
        continue

    timed = [
        r for r in novel
        if r["extension"].lower() in {".vtt", ".srt"}
    ]

    plain = [
        r for r in novel
        if r["extension"].lower() == ".txt"
    ]

    if audio and timed:
        status = "audio-and-timed-transcript"

    elif audio and plain:
        status = "audio-and-plain-transcript"

    elif timed:
        status = "timed-transcript-only"

    else:
        status = "unclassified-text"

    statistics[status] += 1

    results.append({
        "repository": repository,
        "directory": directory,
        "normalized_stem": stem,
        "representative_filename": (
            audio[0]["filename"]
            if audio else novel[0]["filename"]
        ),
        "audio_files": len(audio),
        "txt_files": len(plain),
        "timed_files": len(timed),
        "novel_transcript_blobs": len({
            r["blob_sha"] for r in novel
        }),
        "status": status,
        "audio_paths": " | ".join(
            r["path"] for r in audio
        ),
        "transcript_paths": " | ".join(
            r["path"] for r in novel
        ),
    })

priority = {
    "audio-and-timed-transcript": 0,
    "audio-and-plain-transcript": 1,
    "timed-transcript-only": 2,
    "unclassified-text": 3,
}

results.sort(key=lambda r: (
    priority[r["status"]],
    r["normalized_stem"],
    r["repository"],
))

if results:
    with open(
        "inventories/reverse-inventory.tsv",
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

print("Repository-directory-title groups:", len(groups))

print("\nCLASSIFICATION")

for status, count in sorted(statistics.items()):
    print(f"{status}: {count}")

print("\nUnmatched candidate groups:", len(results))

print("\nHIGH-PRIORITY CANDIDATES")

for r in results:
    if r["status"] == "audio-and-timed-transcript":
        print(
            r["representative_filename"],
            r["repository"],
            r["directory"],
            sep="\t",
        )
