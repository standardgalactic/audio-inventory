import csv
import hashlib
import subprocess
from pathlib import Path

title = "The_Hidden_Curvature_of_Reality"

sources = [
    ("playfloor", f"epistemology/{title}.txt"),
    ("playfloor", f"epistemology/{title}.vtt"),
    ("flyxion-corpus", f"transcripts/playfloor/epistemology/{title}.txt"),
]

def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args]
    )

manifest = Path("inventories/github-media.tsv")

with manifest.open(encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f, delimiter="\t")
    fields = reader.fieldnames
    rows = list(reader)

repairs = []

for repo_name, source_path in sources:
    repo = Path.home() / repo_name
    repository = f"standardgalactic/{repo_name}"

    data = git(repo, "show", f"HEAD:{source_path}")

    assert data.strip(), source_path
    assert b"\x00" not in data, source_path
    assert data.replace(b"^@", b"").strip(), source_path

    if source_path.endswith(".vtt"):
        assert data.startswith(b"WEBVTT")
        assert b"-->" in data

    sha = hashlib.sha1(
        f"blob {len(data)}\0".encode() + data
    ).hexdigest()

    git_sha = git(
        repo, "rev-parse", f"HEAD:{source_path}"
    ).decode().strip()

    assert sha == git_sha

    matches = [
        r for r in rows
        if r["repository"] == repository
        and r["path"] == source_path
    ]

    assert len(matches) == 1, (repository, source_path)

    row = matches[0]
    old_sha = row["blob_sha"]

    blob = Path("blobs") / sha[:2] / sha
    blob.parent.mkdir(parents=True, exist_ok=True)

    if blob.exists():
        assert blob.read_bytes() == data
    else:
        blob.write_bytes(data)

    row["blob_sha"] = sha
    row["size_bytes"] = str(len(data))
    row["tree_sha"] = git(
        repo, "rev-parse", "HEAD"
    ).decode().strip()

    repairs.append({
        "repository": repository,
        "source_path": source_path,
        "previous_blob": old_sha,
        "recovered_blob": sha,
        "recovered_bytes": len(data),
        "historical_source_commit": "d399e1d",
        "recovery_method": "historical-whisper-json-reconstruction",
    })

    print(repository, source_path)
    print("  Previous:", old_sha)
    print("  Recovered:", sha)
    print("  Bytes:", len(data))

with manifest.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(rows)

output = Path("inventories/transcript-repairs.tsv")

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=list(repairs[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(repairs)

print("\nRepaired publication entries:", len(repairs))
print("Distinct recovered blobs:",
      len({r["recovered_blob"] for r in repairs}))
print("Repair manifest:", output)
