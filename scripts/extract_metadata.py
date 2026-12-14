#!/usr/bin/env python3


import json
import socket
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).expanduser().resolve()
host = socket.gethostname().lower()

repo = Path(__file__).resolve().parent.parent
output = repo / "metadata" / f"{host}.jsonl"
output.parent.mkdir(parents=True, exist_ok=True)

files = sorted(
    p for p in (root.rglob("*") if "--recursive" in sys.argv else (root.rglob("*") if "--recursive" in sys.argv else root.glob("*")))
    if p.is_file() and p.suffix.lower() == ".m4a"
)

if not files:
    sys.exit(f"ERROR: No M4A files found in {root}")

with output.open("w", encoding="utf-8") as out:
    for i, path in enumerate(files, 1):
        stat = path.stat()

        record = {
            "host": host,
            "filename": path.name,
            "relative_path": str(path.relative_to(root)),
            "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
        }

        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_format", "-show_streams",
                    "-of", "json", str(path)
                ],
                capture_output=True,
                text=True,
                check=True
            )

            record["probe"] = json.loads(result.stdout)

        except Exception as exc:
            record["error"] = str(exc)

        out.write(json.dumps(record, ensure_ascii=False) + "\n")
        out.flush()

        print(f"[{i}/{len(files)}] {path.name}", flush=True)

print(f"\nSaved {len(files)} records to {output}")
