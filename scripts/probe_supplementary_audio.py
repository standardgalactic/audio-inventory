#!/usr/bin/env python3

import csv
import hashlib
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

with open(
    "inventories/supplementary-audio-object-availability.tsv",
    encoding="utf-8",
) as f:
    objects = list(csv.DictReader(f, delimiter="\t"))

fields = [
    "content_hash",
    "repository",
    "source_path",
    "size_bytes",
    "duration_seconds",
    "format_name",
    "codec_name",
    "sample_rate",
    "channels",
    "bit_rate",
    "creation_time",
    "probe_status",
]

rows = []
metadata = []
counts = Counter()

for i, r in enumerate(objects, 1):
    path = Path(r["blob_path"])
    sha = r["content_hash"]

    row = {
        k: r[k]
        for k in (
            "content_hash",
            "repository",
            "source_path",
            "size_bytes",
        )
    }

    print(
        f"[{i}/{len(objects)}] {r['source_path']}",
        flush=True,
    )

    if not path.is_file():
        status = "missing-blob"

    else:
        data = path.read_bytes()

        actual = hashlib.sha1(
            f"blob {len(data)}\0".encode() + data
        ).hexdigest()

        valid = (
            actual == sha
            and len(data) == int(r["size_bytes"])
        )

        del data

        if not valid:
            status = "integrity-failure"

        else:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v", "error",
                    "-show_format",
                    "-show_streams",
                    "-of", "json",
                    str(path),
                ],
                capture_output=True,
                text=True,
            )

            if result.returncode != 0:
                status = "ffprobe-failure"
                print(result.stderr)

            else:
                probe = json.loads(result.stdout)

                metadata.append({
                    "content_hash": sha,
                    "repository": r["repository"],
                    "source_path": r["source_path"],
                    "probe": probe,
                })

                fmt = probe.get("format", {})

                audio = next(
                    (
                        s for s in probe.get("streams", [])
                        if s.get("codec_type") == "audio"
                    ),
                    {},
                )

                tags = {
                    **audio.get("tags", {}),
                    **fmt.get("tags", {}),
                }

                try:
                    duration = float(
                        fmt.get("duration")
                        or audio.get("duration")
                        or 0
                    )
                except (ValueError, TypeError):
                    duration = 0

                row.update({
                    "duration_seconds": (
                        f"{duration:.6f}"
                        if math.isfinite(duration)
                        and duration > 0 else ""
                    ),
                    "format_name": fmt.get("format_name", ""),
                    "codec_name": audio.get("codec_name", ""),
                    "sample_rate": audio.get("sample_rate", ""),
                    "channels": audio.get("channels", ""),
                    "bit_rate": (
                        audio.get("bit_rate")
                        or fmt.get("bit_rate", "")
                    ),
                    "creation_time": tags.get(
                        "creation_time", ""
                    ),
                })

                if audio and row["duration_seconds"]:
                    status = "verified-audio-duration"
                else:
                    status = "duration-unresolved"

    row["probe_status"] = status

    counts[status] += 1
    rows.append(row)

    print(" ", status, row.get("duration_seconds", ""))

output = Path(
    "inventories/supplementary-audio-metadata.tsv"
)

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fields,
        delimiter="\t",
        lineterminator="\n",
    )

    writer.writeheader()
    writer.writerows(rows)

metadata_path = Path(
    "metadata/supplementary-audio-probes.jsonl"
)

metadata_path.parent.mkdir(
    parents=True, exist_ok=True
)

with metadata_path.open("w", encoding="utf-8") as f:
    for record in metadata:
        f.write(
            json.dumps(record, ensure_ascii=False) + "\n"
        )

print("\nSUPPLEMENTARY AUDIO METADATA")
print()

for status, count in sorted(counts.items()):
    print(f"{status}: {count}")

print()
print("Inventory:", output)
print("Raw metadata:", metadata_path)
