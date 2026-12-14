import re
#!/usr/bin/env python3

import csv
import unicodedata
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(__file__).resolve().parent.parent
INV = ROOT / "inventories"

def normalize(filename):
    stem = Path(filename).stem
    stem = re.sub(r"\s*\(\d+\)$", "", stem)
    stem = unicodedata.normalize("NFKC", stem).casefold()
    stem = stem.replace("judgement", "judgment")

    return "".join(
        c for c in stem
        if c.isalnum() or unicodedata.category(c).startswith("M")
    )

def read_tsv(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

originals = read_tsv(INV / "combined-chronological.tsv")
media = read_tsv(INV / "github-media.tsv")

index = defaultdict(list)

for row in media:
    key = normalize(row["filename"])
    if key:
        index[key].append(row)

matches = []
coverage = []

for original in originals:
    filename = original["filename"]
    key = normalize(filename)

    candidates = index.get(key, []) if key else []
    extensions = Counter(r["extension"] for r in candidates)

    for candidate in candidates:
        exact = (
            Path(filename).stem ==
            Path(candidate["filename"]).stem
        )

        matches.append([
            original["host"],
            filename,
            original["chronology_time"],
            candidate["repository"],
            candidate["path"],
            candidate["extension"],
            candidate["size_bytes"],
            candidate["blob_sha"],
            "exact-stem" if exact else "normalized-stem",
        ])

    has_audio = any(
        extensions[e]
        for e in [".mp3", ".m4a", ".wav", ".ogg", ".opus"]
    )

    has_vtt = bool(extensions[".vtt"])
    has_txt = bool(extensions[".txt"])
    has_srt = bool(extensions[".srt"])

    coverage.append([
        original["host"],
        filename,
        original["chronology_time"],
        int(has_audio),
        int(has_vtt),
        int(has_txt),
        int(has_srt),
        len(candidates),
        len(set(r["repository"] for r in candidates)),
    ])

with (INV / "derivative-matches.tsv").open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.writer(f, delimiter="\t")
    writer.writerow([
        "host",
        "original_filename",
        "chronology_time",
        "repository",
        "path",
        "extension",
        "size_bytes",
        "blob_sha",
        "match_method",
    ])
    writer.writerows(matches)

with (INV / "publication-coverage.tsv").open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.writer(f, delimiter="\t")
    writer.writerow([
        "host",
        "original_filename",
        "chronology_time",
        "has_audio",
        "has_vtt",
        "has_txt",
        "has_srt",
        "candidate_count",
        "repository_count",
    ])
    writer.writerows(coverage)

print("Original recordings:       ", len(originals))
print("Candidate derivative links:", len(matches))
print("Matched recordings:        ", sum(r[7] > 0 for r in coverage))
print("Audio matches:             ", sum(r[3] for r in coverage))
print("VTT matches:               ", sum(r[4] for r in coverage))
print("TXT matches:               ", sum(r[5] for r in coverage))
print("SRT matches:               ", sum(r[6] for r in coverage))
print("Any transcript match:      ",
      sum(bool(r[4] or r[5] or r[6]) for r in coverage))
print("No transcript match:       ",
      sum(not (r[4] or r[5] or r[6]) for r in coverage))
print("Completely unmatched:      ", sum(r[7] == 0 for r in coverage))
print("Multiple repositories:     ", sum(r[8] > 1 for r in coverage))
