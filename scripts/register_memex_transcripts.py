import csv
import hashlib
from pathlib import Path

home = Path.home()
root = Path.cwd()
rows = []

def register(original, path, provenance, model=""):
    if not path.is_file():
        print(f"Missing: {path}")
        return

    if path.suffix.lower() not in {".txt", ".vtt"}:
        return

    rows.append({
        "host": "memex",
        "original_filename": original,
        "relative_path": str(path.relative_to(home)),
        "extension": path.suffix.lower(),
        "size_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "provenance": provenance,
        "model": model,
    })

report = root / "analysis/memex-local-recovery.txt"
original = None

for line in report.read_text().splitlines():
    line = line.strip()

    if line.endswith(".m4a"):
        original = Path(line).name
    elif original and line.startswith(str(home) + "/"):
        register(original, Path(line), "local-recovery")

queue = root / "queues/memex-whisper.txt"
out = home / "audio-transcription/memex"

for original in queue.read_text().splitlines():
    original = original.strip()
    if not original:
        continue

    stem = Path(original).stem

    for ext in (".txt", ".vtt"):
        register(
            original,
            out / (stem + ext),
            "new-transcription",
            "large-v3-turbo"
        )

fields = [
    "host",
    "original_filename",
    "relative_path",
    "extension",
    "size_bytes",
    "sha256",
    "provenance",
    "model",
]

destination = root / "inventories/memex-transcripts.tsv"

with destination.open("w") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

print(f"Registered transcript files: {len(rows)}")
print(f"Distinct recordings: {len(set(r['original_filename'] for r in rows))}")
print(f"Inventory: {destination}")
