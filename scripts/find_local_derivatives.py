import csv
import os
import re
import sys
import unicodedata
from pathlib import Path
from collections import defaultdict

def normalize(filename):
    stem = Path(filename).stem
    stem = re.sub(r"\s*\(\d+\)$", "", stem)
    stem = unicodedata.normalize("NFKC", stem).casefold()
    stem = stem.replace("judgement", "judgment")
    return "".join(
        c for c in stem
        if c.isalnum() or unicodedata.category(c).startswith("M")
    )

root = Path(sys.argv[1]).expanduser()
host = sys.argv[2].lower()

with open(
    "inventories/publication-coverage.tsv",
    encoding="utf-8"
) as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

missing = {
    normalize(r["original_filename"]): r["original_filename"]
    for r in rows
    if r["host"] == host
    and not any(
        r[f"has_{ext}"] == "1"
        for ext in ("txt", "vtt", "srt")
    )
}

matches = defaultdict(list)

extensions = {".mp3", ".txt", ".vtt", ".srt"}

excluded = {
    ".git", ".cache", ".venv", "venv",
    "node_modules", "__pycache__", "audio-inventory"
}

print(f"Searching {root} for {len(missing)} recordings")

for directory, dirs, files in os.walk(root):
    dirs[:] = [d for d in dirs if d not in excluded]

    for filename in files:
        if Path(filename).suffix.lower() not in extensions:
            continue

        key = normalize(filename)

        if key in missing:
            matches[key].append(str(Path(directory) / filename))

for key, name in missing.items():
    print(f"\n{name}")

    if matches.get(key):
        for path in sorted(matches[key]):
            print(f"    {path}")
    else:
        print("    No local derivatives")

print("\nLOCAL RECOVERY SUMMARY")
print("=" * 50)
print("Outstanding recordings:", len(missing))
print("Local matches:", len(matches))
print("Still unmatched:", len(missing) - len(matches))
