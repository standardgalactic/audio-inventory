#!/usr/bin/env python3

import csv
import re
import html
import hashlib
import unicodedata

from pathlib import Path
from collections import defaultdict, Counter
from itertools import combinations
from difflib import SequenceMatcher


def read_tsv(path):
    with Path(path).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, fields, rows):
    with Path(path).open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fields, delimiter="\t"
        )
        writer.writeheader()
        writer.writerows(rows)


def extract_words(raw, extension):
    if extension.lower().lstrip(".") in {"srt", "vtt"}:
        parts = []

        for block in re.split(r"\n\s*\n", raw):
            lines = block.splitlines()

            for i, line in enumerate(lines):
                if "-->" in line:
                    parts.extend(lines[i + 1:])
                    break

        raw = " ".join(parts)
        raw = html.unescape(re.sub(r"<[^>]+>", "", raw))

    else:
        raw = re.sub(
            r"\A---\s*\n.*?\n---\s*\n",
            "",
            raw,
            flags=re.S,
        )

        raw = raw.replace("{% raw %}", "")
        raw = raw.replace("{% endraw %}", "")

    raw = unicodedata.normalize("NFKC", raw).casefold()

    return re.findall(r"\b\w+\b", raw)


def load_words(row):
    sha = row["content_hash"]
    path = Path("blobs") / sha[:2] / sha

    data = path.read_bytes()

    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            raw = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    return extract_words(raw, row["extension"])


def filename_evidence(filename):
    name = Path(filename).stem.casefold()

    evidence = []

    if re.search(r"[-_ ]large$", name):
        evidence.append("probable-whisper-large")

    if re.search(r"\.old(?:\.old)*$", name):
        evidence.append("archived-revision")

    return "|".join(evidence) or "unspecified"


clusters = read_tsv(
    "inventories/supplementary-clusters.tsv"
)

source = read_tsv(
    "analysis/supplementary-primary-comparison.tsv"
)

variants = defaultdict(list)

for r in source:
    if r["status"] == "potential-additional-recording":
        variants[r["lexical_sha256"]].append(r)

documents = {}
problems = []

for lexical, rows in variants.items():
    rows.sort(
        key=lambda r: (
            r["extension"].lower().lstrip(".") != "txt",
            r["repository"],
            r["source_path"],
        )
    )

    r = rows[0]
    words = load_words(r)

    calculated = hashlib.sha256(
        " ".join(words).encode("utf-8")
    ).hexdigest()

    if calculated != lexical:
        problems.append(r["filename"])
        continue

    documents[lexical] = (r, words)

results = []
examples = []
substitutions = Counter()
classification_counts = Counter()

for cluster in clusters:
    members = cluster["member_lexical_hashes"].split("|")

    if len(members) < 2:
        continue

    for ha, hb in combinations(members, 2):
        if ha not in documents or hb not in documents:
            continue

        a, wa = documents[ha]
        b, wb = documents[hb]

        matcher = SequenceMatcher(
            None, wa, wb, autojunk=False
        )

        replaced_a = 0
        replaced_b = 0
        inserted = 0
        deleted = 0
        edit_blocks = 0
        isolated_substitutions = 0
        largest_block = 0
        terminal_edits = 0

        pair_examples = []

        for tag, i, j, k, l in matcher.get_opcodes():
            if tag == "equal":
                continue

            edit_blocks += 1

            size_a = j - i
            size_b = l - k
            size = max(size_a, size_b)

            largest_block = max(largest_block, size)

            if (
                i >= 0.95 * len(wa)
                and k >= 0.95 * len(wb)
            ):
                terminal_edits += size

            if tag == "replace":
                replaced_a += size_a
                replaced_b += size_b

                if size_a == size_b == 1:
                    isolated_substitutions += 1

                    key = tuple(sorted((wa[i], wb[k])))
                    substitutions[key] += 1

            elif tag == "insert":
                inserted += size_b

            elif tag == "delete":
                deleted += size_a

            if len(pair_examples) < 20:
                pair_examples.append(
                    f"{tag:8s} "
                    f"{' '.join(wa[i:j][:15])!r}"
                    f" <=> "
                    f"{' '.join(wb[k:l][:15])!r}"
                )

        similarity = matcher.ratio()

        evidence_a = filename_evidence(a["filename"])
        evidence_b = filename_evidence(b["filename"])

        if "probable-whisper-large" in (
            evidence_a + "|" + evidence_b
        ):
            classification = "probable-model-variation"

        elif (
            edit_blocks
            and isolated_substitutions / edit_blocks >= 0.70
            and similarity >= 0.995
        ):
            classification = "isolated-lexical-corrections"

        elif largest_block >= 50:
            classification = "substantial-local-revision"

        elif similarity >= 0.995:
            classification = "minor-lexical-revision"

        else:
            classification = "distributed-transcript-variation"

        classification_counts[classification] += 1

        results.append({
            "cluster_id": cluster["cluster_id"],
            "filename_a": a["filename"],
            "filename_b": b["filename"],
            "lexical_hash_a": ha,
            "lexical_hash_b": hb,
            "words_a": len(wa),
            "words_b": len(wb),
            "similarity": f"{similarity:.6f}",
            "edit_blocks": edit_blocks,
            "isolated_substitutions": isolated_substitutions,
            "replaced_words_a": replaced_a,
            "replaced_words_b": replaced_b,
            "inserted_words": inserted,
            "deleted_words": deleted,
            "largest_edit_block": largest_block,
            "terminal_edit_words": terminal_edits,
            "filename_evidence_a": evidence_a,
            "filename_evidence_b": evidence_b,
            "revision_class": classification,
        })

        examples.extend([
            "=" * 78,
            a["filename"],
            b["filename"],
            f"Similarity: {similarity:.6f}",
            f"Classification: {classification}",
            "",
            *pair_examples,
            "",
        ])

output = Path(
    "analysis/supplementary-revision-comparison.tsv"
)

if results:
    write_tsv(output, list(results[0]), results)

report = Path(
    "analysis/supplementary-revision-examples.txt"
)

report.write_text(
    "\n".join(examples),
    encoding="utf-8",
)

print("SUPPLEMENTARY TRANSCRIPTION REVISION ANALYSIS")
print("=" * 72)
print("Clusters:", len(clusters))
print("Variant pairs analysed:", len(results))
print("Normalization discrepancies:", len(problems))

for name in problems:
    print("NORMALIZATION:", name)

print("\nREVISION CLASSIFICATION")

for name, count in classification_counts.most_common():
    print(f"{count:4d}  {name}")

print("\nAGGREGATE EDIT OPERATIONS")

for field in (
    "edit_blocks",
    "isolated_substitutions",
    "replaced_words_a",
    "replaced_words_b",
    "inserted_words",
    "deleted_words",
    "terminal_edit_words",
):
    print(
        f"{field:28s}",
        sum(int(r[field]) for r in results),
    )

print("\nMOST FREQUENT SINGLE-WORD SUBSTITUTIONS")

for (a, b), count in substitutions.most_common(50):
    print(f"{count:4d}  {a} <=> {b}")

print("\nOutput:", output)
print("Examples:", report)
