import csv
from pathlib import Path
from collections import defaultdict, Counter

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

reverse = read("inventories/reverse-inventory.tsv")
media = read("inventories/github-media.tsv")

unclassified = {
    (r["repository"], r["directory"], r["normalized_stem"])
    for r in reverse
    if r["status"] == "unclassified-text"
}

paths = set()

for r in reverse:
    if r["status"] != "unclassified-text":
        continue

    for path in r["transcript_paths"].split("|"):
        if path:
            paths.add((r["repository"], path))

repositories = defaultdict(list)
hashes = set()
sizes = Counter()
candidates = []

for r in media:
    if r["extension"].lower() != ".txt":
        continue

    if (r["repository"], r["path"]) not in paths:
        continue

    size = int(r["size_bytes"] or 0)
    hashes.add(r["blob_sha"])

    if size < 1000:
        sizes["under 1 KB"] += 1
    elif size < 5000:
        sizes["1-5 KB"] += 1
    elif size < 15000:
        sizes["5-15 KB"] += 1
    elif size < 30000:
        sizes["15-30 KB"] += 1
    elif size < 80000:
        sizes["30-80 KB"] += 1
    elif size < 150000:
        sizes["80-150 KB"] += 1
    else:
        sizes["150 KB and above"] += 1

    repositories[r["repository"]].append(r)

    if 5000 <= size <= 150000:
        candidates.append(r)

print("TXT-ONLY DISCOVERY SURVEY")
print("=" * 72)

print("Unclassified publication groups:", len(unclassified))
print("Distinct TXT content hashes:", len(hashes))
print("Repositories represented:", len(repositories))
print("Size-screened associations:", len(candidates))
print("Size-screened distinct blobs:",
      len({r["blob_sha"] for r in candidates}))

print("\nFILE SIZE DISTRIBUTION")

for name, count in sizes.items():
    print(f"{count:7d}  {name}")

print("\nREPOSITORY DISTRIBUTION")
print(f"{'Files':>8} {'Blobs':>8} {'Candidates':>12}  Repository")

for repo, rows in sorted(
    repositories.items(),
    key=lambda item: -len(item[1])
):
    unique = len({r["blob_sha"] for r in rows})

    plausible = sum(
        5000 <= int(r["size_bytes"] or 0) <= 150000
        for r in rows
    )

    print(
        f"{len(rows):8d} {unique:8d} "
        f"{plausible:12d}  {repo}"
    )

output = Path("inventories/txt-only-candidates.tsv")

if candidates:
    with output.open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(candidates[0]),
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(candidates)

print("\nOutput:", output)
