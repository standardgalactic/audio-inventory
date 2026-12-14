#!/usr/bin/env python3

import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent

fields = [
    "host",
    "filename",
    "creation_time",
    "mtime_ns",
    "encoder",
    "codec",
    "profile",
    "sample_rate",
    "channels",
    "channel_layout",
    "bit_rate",
    "duration_seconds",
    "size_bytes",
    "encoding_regime",
]

rows = []

for path in sorted((root / "metadata").glob("*.jsonl")):
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        probe = r.get("probe", {})
        fmt = probe.get("format", {})
        tags = fmt.get("tags", {})

        stream = next(
            (s for s in probe.get("streams", [])
             if s.get("codec_type") == "audio"),
            {}
        )

        encoder = tags.get("encoder", "")
        channels = stream.get("channels")
        bitrate = int(fmt.get("bit_rate") or 0)

        if encoder == "Google" and channels == 2 and bitrate >= 200000:
            regime = "google-stereo"
        elif encoder == "Google" and channels == 1 and 90000 <= bitrate <= 110000:
            regime = "google-mono"
        else:
            regime = "other"

        rows.append({
            "host": path.stem,
            "filename": r.get("filename", ""),
            "creation_time": tags.get("creation_time", ""),
            "mtime_ns": r.get("mtime_ns", ""),
            "encoder": encoder,
            "codec": stream.get("codec_name", ""),
            "profile": stream.get("profile", ""),
            "sample_rate": stream.get("sample_rate", ""),
            "channels": channels,
            "channel_layout": stream.get("channel_layout", ""),
            "bit_rate": bitrate,
            "duration_seconds": fmt.get("duration", ""),
            "size_bytes": r.get("size", fmt.get("size", "")),
            "encoding_regime": regime,
        })

rows.sort(key=lambda r: (r["host"], r["filename"]))

output = root / "inventories" / "encoding.tsv"

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

print(f"Saved {len(rows)} records to {output}")
