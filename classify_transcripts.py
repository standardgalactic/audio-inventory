import csv
from pathlib import Path, PurePosixPath
from collections import defaultdict, Counter

root = Path("inventories")
source = root / "github-media.tsv"

audio = {".mp3", ".m4a", ".wav", ".ogg", ".opus"}
subtitles = {".vtt", ".srt"}

with source.open() as f:
    reader = csv.DictReader(f, delimiter="\t")
    fields = reader.fieldnames
    rows = list(reader)

groups = defaultdict(list)

for row in rows:
    p = PurePosixPath(row["path"])
    key = (
        row["repository"],
        str(p.parent),
        p.stem
    )
    groups[key].append(row)

selected = []
untranscribed = []

for members in groups.values():
    exts = {r["extension"].lower() for r in members}

    for row in members:
        ext = row["extension"].lower()

        if ext in subtitles:
            selected.append(row)

        elif ext == ".txt" and exts & (audio | subtitles):
            selected.append(row)

        elif ext == ".mp3" and not exts & (
            subtitles | {".txt"}
        ):
            untranscribed.append(row)

unique = {}

for row in selected:
    unique.setdefault(row["blob_sha"], row)

def write_tsv(name, records):
    with (root / name).open("w") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fields,
            delimiter="\t",
            lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records)

write_tsv("github-transcripts.tsv", selected)
write_tsv("github-transcripts-unique.tsv", unique.values())
write_tsv("github-untranscribed.tsv", untranscribed)

print("TRANSCRIPT INVENTORY")
print("=" * 50)
print(f"Transcript files:       {len(selected):,}")
print(f"Unique transcript blobs:{len(unique):,}")
print(f"Duplicate references:   {len(selected)-len(unique):,}")
print(f"Untranscribed MP3s:      {len(untranscribed):,}")

counts = Counter()
sizes = Counter()

for row in unique.values():
    ext = row["extension"].lower()
    counts[ext] += 1
    sizes[ext] += int(row["size_bytes"] or 0)

print()
print(f"{'Extension':<12}{'Unique':>10}{'MiB':>12}")

for ext, count in counts.most_common():
    print(
        f"{ext:<12}"
        f"{count:>10,}"
        f"{sizes[ext]/1048576:>12,.2f}"
    )

print()
print(f"Total download: {sum(sizes.values())/1048576:,.2f} MiB")
