#!/usr/bin/env python3

import csv
import json
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

root = Path(__file__).resolve().parent.parent
inventories = root / "inventories"
metadata = root / "metadata"

fields = [
    "creation_time",
    "mtime_ns",
    "duration_seconds",
    "size_bytes",
    "filename",
    "host",
    "relative_path",
    "chronology_time",
    "chronology_source",
    "probe_status",
]

combined = []

def write_tsv(path, rows):
    rows = sorted(rows, key=lambda r: (
        not bool(r["chronology_time"]),
        r["chronology_time"],
        r["filename"]
    ))

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"{path.name}: {len(rows)} records")


for path in sorted(metadata.glob("*.jsonl")):
    rows = []

    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        fmt = r.get("probe", {}).get("format", {})
        tags = fmt.get("tags", {})

        creation = tags.get("creation_time", "")
        mtime = r.get("mtime_ns", "")
        chronology = creation
        source = "embedded" if creation else "unknown"

        if not chronology and mtime:
            chronology = datetime.fromtimestamp(
                int(mtime) / 1e9, timezone.utc
            ).isoformat().replace("+00:00", "Z")
            source = "filesystem"

        rows.append({
            "creation_time": creation,
            "mtime_ns": mtime,
            "duration_seconds": fmt.get("duration", ""),
            "size_bytes": r.get("size", fmt.get("size", "")),
            "filename": r.get("filename", ""),
            "host": path.stem,
            "relative_path": r.get("relative_path", ""),
            "chronology_time": chronology,
            "chronology_source": source,
            "probe_status": "ok" if fmt else "failed",
        })

    write_tsv(
        inventories / f"{path.stem}-chronological.tsv",
        rows
    )
    combined.extend(rows)

write_tsv(
    inventories / "combined-chronological.tsv",
    combined
)

durations = [
    float(r["duration_seconds"])
    for r in combined
    if r["duration_seconds"]
]

dates = sorted(
    r["creation_time"]
    for r in combined
    if r["creation_time"]
)

sizes = sum(int(r["size_bytes"] or 0) for r in combined)
months = Counter(d[:7] for d in dates)
hosts = Counter(r["host"] for r in combined)
sources = Counter(r["chronology_source"] for r in combined)
statuses = Counter(r["probe_status"] for r in combined)

print("\nCORPUS STATISTICS")
print("=" * 60)
print(f"Total records:        {len(combined)}")
print(f"Unique filenames:     {len(set(r['filename'] for r in combined))}")
print(f"Successful probes:    {statuses['ok']}")
print(f"Failed probes:        {statuses['failed']}")
print(f"Embedded timestamps:  {sources['embedded']}")
print(f"Filesystem fallbacks: {sources['filesystem']}")
print(f"Unknown dates:        {sources['unknown']}")
print(f"Total audio hours:    {sum(durations)/3600:.2f}")
print(f"Total audio days:     {sum(durations)/86400:.2f}")
print(f"Storage (GiB):        {sizes/1024**3:.2f}")

if durations:
    print(f"Mean duration (min):  {sum(durations)/len(durations)/60:.2f}")

if dates:
    print(f"Earliest creation:    {dates[0]}")
    print(f"Latest creation:      {dates[-1]}")

print("\nRECORDS BY HOST")
for host, count in sorted(hosts.items()):
    print(f"{host:20s} {count:5d}")

print("\nMONTHLY GENERATION CHRONOLOGY")
for month, count in sorted(months.items()):
    print(f"{month}  {count:4d}  {'#' * count}")
