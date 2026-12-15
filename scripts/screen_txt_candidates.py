import csv
import re
import unicodedata
from pathlib import Path
from collections import defaultdict, Counter

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def normalize(name):
    name = Path(name).stem
    name = unicodedata.normalize("NFKC", name)
    name = re.sub(r"[_-]+", " ", name)
    return " ".join(name.casefold().split())

rows = read("inventories/txt-only-active.tsv")

known = {
    r["content_hash"]
    for r in read("inventories/transcript-catalogue.tsv")
    if r["hash_algorithm"] == "git-sha1"
}

supplementary = {
    r["content_hash"]
    for r in read(
        "analysis/supplementary-primary-comparison.tsv"
    )
}

groups = defaultdict(list)

for r in rows:
    groups[r["blob_sha"]].append(r)

results = []

for sha, associations in groups.items():
    r = associations[0]

    names = [
        normalize(a["filename"])
        for a in associations
    ]

    signals = set()

    for name in names:
        if re.match(
            r"^(why|how|what|when|where|can|could|"
            r"does|do|is|are|will|should)\b",
            name,
        ):
            signals.add("interrogative-title")

        if re.match(
            r"^(the hidden|the secret|the surprising|"
            r"the real|the truth|the science|"
            r"the physics|the mathematics|"
            r"the paradox|the problem)\b",
            name,
        ):
            signals.add("explanatory-title")

        if re.search(
            r"\b(audio overview|deep dive|podcast|"
            r"notebooklm|audio debate)\b",
            name,
        ):
            signals.add("explicit-audio-label")

    blob = Path("blobs") / sha[:2] / sha

    if sha in known:
        status = "known-primary-content"
    elif sha in supplementary:
        status = "known-supplementary-content"
    elif blob.is_file():
        status = "locally-available"
    else:
        status = "retrieval-required"

    results.append({
        "blob_sha": sha,
        "repository": r["repository"],
        "source_path": r["path"],
        "filename": r["filename"],
        "size_bytes": r["size_bytes"],
        "associations": len(associations),
        "availability": status,
        "filename_signals": "|".join(sorted(signals)),
        "signal_count": len(signals),
        "blob_path": str(blob),
    })

results.sort(key=lambda r: (
    -r["signal_count"],
    r["repository"],
    r["source_path"],
))

output = Path("inventories/txt-only-screened.tsv")

with output.open(
    "w", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(
        f, fieldnames=list(results[0]), delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(results)

print("DISTINCT BLOB SCREENING")
print("=" * 72)

for status, count in Counter(
    r["availability"] for r in results
).most_common():
    print(f"{count:6d}  {status}")

print("\nFILENAME SIGNALS")

for signal, count in Counter(
    signal
    for r in results
    for signal in r["filename_signals"].split("|")
    if signal
).most_common():
    print(f"{count:6d}  {signal}")

novel = [
    r for r in results
    if not r["availability"].startswith("known-")
]

promising = [
    r for r in novel
    if r["signal_count"]
]

print("\nNovel candidate blobs:", len(novel))
print("Candidates with filename signals:", len(promising))
print("Promising candidates requiring retrieval:",
      sum(r["availability"] == "retrieval-required"
          for r in promising))

print("\nPROMISING CANDIDATE FILENAMES")

for r in promising:
    print(
        r["availability"],
        r["repository"],
        r["filename"],
        sep="\t",
    )

print("\nOutput:", output)
