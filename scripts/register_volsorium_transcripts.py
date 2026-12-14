import csv
import hashlib
from pathlib import Path

home = Path.home()
root = Path.cwd()
rows = []

blob_dir = root / "blobs/local-sha256"
blob_dir.mkdir(parents=True, exist_ok=True)

def register(original, path, provenance, model=""):
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Missing or empty transcript: {path}")

    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    blob = blob_dir / digest

    if not blob.exists():
        blob.write_bytes(data)

    if hashlib.sha256(blob.read_bytes()).hexdigest() != digest:
        raise RuntimeError(f"Blob verification failed: {blob}")

    rows.append({
        "host": "volsorium",
        "original_filename": original,
        "relative_path": str(path.relative_to(home)),
        "extension": path.suffix.lower(),
        "size_bytes": len(data),
        "sha256": digest,
        "provenance": provenance,
        "model": model,
    })

    print(f"Registered: {path.name} [{provenance}]")

# Previously recovered transcripts from Volsorium.

recovered = home / "audio-transfer/transcripts"

for stem in (
    "Reclaiming_human_context_from_digital_grids",
    "Rival_AIs_design_the_MEM-8_architecture",
):
    for ext in (".txt", ".vtt"):
        register(
            stem + ".m4a",
            recovered / (stem + ext),
            "local-recovery",
        )

# Newly generated transcripts processed on Memex.

queue = home / "audio-transfer/volsorium-whisper.txt"
out = home / "audio-transcription/volsorium"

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
            "large-v3-turbo",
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

destination = root / "inventories/volsorium-transcripts.tsv"

with destination.open("w") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

print()
print(f"Registered transcript files: {len(rows)}")
print(f"Distinct recordings: {len(set(r['original_filename'] for r in rows))}")
print(f"Inventory: {destination}")
