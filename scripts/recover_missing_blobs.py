import sys
import base64
import csv
import hashlib
import json
import subprocess
from pathlib import Path

with open((sys.argv[1] if len(sys.argv) > 1 else "inventories/missing-github-blobs.tsv")) as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

success = 0
failures = 0

for i, r in enumerate(rows, 1):
    digest = r["content_hash"]
    target = Path(r["blob_path"])

    if target.is_file():
        continue

    print(f"[{i}/{len(rows)}] "
          f"{r['repository']}/{r['source_path']}",
          flush=True)

    try:
        result = subprocess.check_output([
            "gh", "api",
            f"repos/{r['repository']}/git/blobs/{digest}"
        ])

        obj = json.loads(result)
        data = base64.b64decode(obj["content"])

        actual = hashlib.sha1(
            f"blob {len(data)}\0".encode() + data
        ).hexdigest()

        if actual != digest:
            raise ValueError("Git blob hash mismatch")

        target.parent.mkdir(parents=True, exist_ok=True)

        tmp = target.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(target)

        success += 1

    except Exception as e:
        failures += 1
        print("FAILED:", e, flush=True)

print("Recovered:", success)
print("Failures:", failures)
