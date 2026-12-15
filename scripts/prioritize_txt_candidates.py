import csv
from collections import Counter, defaultdict
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def write(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)

profiles = {
    r["repository"].casefold(): r
    for r in read("inventories/repository-provenance.tsv")
}

rows = read("inventories/txt-only-candidates.tsv")

counts = Counter()
blobs = defaultdict(set)

for r in rows:
    repo = r["repository"]

    if "/" not in repo:
        repo = "standardgalactic/" + repo

    profile = profiles.get(repo.casefold(), {})

    r["content_profile"] = profile.get(
        "content_profile", "unclassified"
    )

    r["discovery_priority"] = profile.get(
        "discovery_priority", "normal"
    )

    priority = r["discovery_priority"]

    counts[priority] += 1
    blobs[priority].add(r["blob_sha"])

order = {"high": 0, "normal": 1, "low": 2}

rows.sort(key=lambda r: (
    order[r["discovery_priority"]],
    r["repository"],
    r["path"],
))

fields = list(rows[0])

write(
    "inventories/txt-only-prioritized.tsv",
    rows,
    fields,
)

active = [
    r for r in rows
    if r["discovery_priority"] != "low"
]

deferred = [
    r for r in rows
    if r["discovery_priority"] == "low"
]

write(
    "inventories/txt-only-active.tsv",
    active,
    fields,
)

write(
    "inventories/txt-only-deferred.tsv",
    deferred,
    fields,
)

assert len(active) + len(deferred) == len(rows)

print("TXT-ONLY DISCOVERY PRIORITIES")
print("=" * 64)

for name in order:
    print(
        f"{name:8s}",
        f"{counts[name]:7d} associations",
        f"{len(blobs[name]):7d} distinct blobs",
    )

print()
print("Total associations:", len(rows))
print("Active associations:", len(active))
print("Deferred associations:", len(deferred))
print("Active distinct blobs:",
      len({r["blob_sha"] for r in active}))
print("Deferred distinct blobs:",
      len({r["blob_sha"] for r in deferred}))
print("Deferred percentage:",
      f"{100 * len(deferred) / len(rows):.2f}%")
