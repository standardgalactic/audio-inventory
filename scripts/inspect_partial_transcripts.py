import csv
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
from transcript_normalization import read_words


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


sources = defaultdict(list)

for r in read(
    "analysis/supplementary-primary-comparison.tsv"
):
    sources[r["lexical_sha256"]].append(r)


def load(lexical):
    rows = sorted(
        sources[lexical],
        key=lambda r: (
            r["extension"] != ".txt",
            r["repository"],
            r["source_path"],
        ),
    )

    r = rows[0]
    sha = r["content_hash"]
    path = Path("blobs") / sha[:2] / sha

    return r, read_words(path, r["extension"])


pairs = read(
    "analysis/supplementary-variant-comparison.tsv"
)

for r in pairs:
    if r["status"] != "possible-partial-transcript":
        continue

    a, wa = load(r["lexical_hash_a"])
    b, wb = load(r["lexical_hash_b"])

    if len(wa) > len(wb):
        a, b = b, a
        wa, wb = wb, wa

    matcher = SequenceMatcher(
        None, wa, wb, autojunk=False
    )

    blocks = [
        block for block in matcher.get_matching_blocks()
        if block.size
    ]

    matched = sum(block.size for block in blocks)

    print("=" * 78)
    print("SHORT:", a["filename"], len(wa))
    print("LONG: ", b["filename"], len(wb))
    print("SHORT SOURCE:", a["repository"], a["source_path"])
    print("LONG SOURCE: ", b["repository"], b["source_path"])
    print("Shorter transcript matched:", f"{matched/len(wa):.2%}")

    print(
        "Matching span in longer transcript:",
        blocks[0].b,
        "to",
        blocks[-1].b + blocks[-1].size,
        "of",
        len(wb),
    )

    print("\nSUBSTANTIAL DIFFERENCES")

    for tag, i, j, k, l in matcher.get_opcodes():
        if tag == "equal":
            continue

        if max(j-i, l-k) < 100:
            continue

        print(
            f"\n{tag}: short[{i}:{j}] "
            f"long[{k}:{l}]"
        )

        print("LONGER PASSAGE START:")
        print(" ".join(wb[k:min(k+60, l)]))

        print("LONGER PASSAGE END:")
        print(" ".join(wb[max(k, l-60):l]))

    print("\nSHORT TRANSCRIPT ENDING:")
    print(" ".join(wa[-100:]))

    print("\nLONG TRANSCRIPT ENDING:")
    print(" ".join(wb[-100:]))
    print()
