import csv
from pathlib import Path

original = "9500131793caf312375bcea072f946a47f4e632f"
derived = "307e3e038610f7a1798b9cfd1cec3e5576f4d318"
timed = "0e2837a87fcd00cd2278ba6279ec02197c7b47ff"
audio = "595ae194f2054b6984bca83d87fbabad50346251"

def read_blob(sha):
    return (Path("blobs") / sha[:2] / sha).read_bytes()

a = read_blob(original)
b = read_blob(derived)

assert len(a) == 46220
assert len(b) == 92441
assert a == b"\x00" * len(a)
assert b == a.replace(b"\x00", b"^@") + b"\n"

rows = [{
    "recording_title": "The Hidden Curvature of Reality",
    "original_repository": "standardgalactic/playfloor",
    "original_blob": original,
    "original_bytes": len(a),
    "original_condition": "entirely-null-bytes",
    "derived_repository": "standardgalactic/flyxion-corpus",
    "derived_blob": derived,
    "derived_bytes": len(b),
    "derived_condition": "literal-caret-null-notation",
    "relationship": "exact-caret-notation-transformation",
    "timed_transcript_blob": timed,
    "published_audio_blob": audio,
    "verification_status": "byte-level-verified",
}]

output = Path("inventories/corrupted-transcript-lineage.tsv")

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(rows[0]),
        delimiter="\t",
    )
    writer.writeheader()
    writer.writerows(rows)

print("Verified corruption relationship")
print("Original bytes:", len(a))
print("Derived bytes:", len(b))
print("Output:", output)
