import csv
from pathlib import Path
from collections import defaultdict

root = Path.cwd()

with (root / "analysis/transcript-format-comparison.tsv").open() as f:
    comparisons = list(csv.DictReader(f, delimiter="\t"))

with (root / "inventories/transcript-catalogue.tsv").open() as f:
    catalogue = list(csv.DictReader(f, delimiter="\t"))

exceptional = {
    (r["host"], r["original_filename"])
    for r in comparisons
    if r["lexical_similarity"]
    and float(r["lexical_similarity"]) < 0.95
}

additional = {
    "Thermodynamics_of_Thought.m4a",
    "Matter_Math_Mind_Same_Statistical_Laws.m4a",
}

exceptional.update(
    (r["host"], r["original_filename"])
    for r in catalogue
    if r["original_filename"] in additional
)

groups = defaultdict(list)

for row in catalogue:
    key = (row["host"], row["original_filename"])

    if key in exceptional:
        groups[key].append(row)

for (host, original), rows in sorted(groups.items()):
    print("\n" + "=" * 80)
    print(original)
    print("Original host:", host)
    print("=" * 80)

    variants = defaultdict(list)

    for row in rows:
        key = (row["extension"], row["blob_path"])
        variants[key].append(row)

    for (ext, blob_path), associations in sorted(variants.items()):
        path = root / blob_path

        if not path.is_file():
            continue

        text = path.read_text(
            encoding="utf-8-sig",
            errors="replace",
        )

        print(f"\nFORMAT: {ext}")
        print(f"BLOB: {blob_path}")
        print(f"BYTES: {path.stat().st_size}")

        for row in associations:
            print(
                "SOURCE:",
                row["repository"] or row["provenance"],
                row["source_path"],
            )

        print("\nBEGINNING:")
        print(text[:1000] or "[EMPTY]")

        print("\nENDING:")
        print(text[-600:] or "[EMPTY]")

print("\nRecordings inspected:", len(groups))
