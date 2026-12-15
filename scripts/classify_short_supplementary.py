import csv
import unicodedata
from pathlib import Path
from collections import Counter

manifest = Path(
    "inventories/reverse-transcript-manifest.tsv"
)

output = Path(
    "inventories/supplementary-classifications.tsv"
)

def normalize(name):
    name = name.removesuffix(".txt")
    name = unicodedata.normalize("NFKC", name).casefold()
    return "".join(c for c in name if c.isalnum())

groups = {
    "song-adaptation": [
        "Pars Tui Mundi",
        "Μέρος τοῦ Κόσμου",
    ],

    "song": [
        "Kelp Dreams",
        "صرخة في الضباب",
        "malignant_novelty",
        "Bot Parade",
        "You don't say, Bot？",
        "baile_excesivo",
        "Bubblegum Economy",
        "مجرة الفوضى",
        "healing_the_jagged_edge",
        "concrete_cracks",
        "Inflation without Expansion",
        "Vertical Scaling",
        "Genius, Prodigy, and Talent",
        "Grey Areas",
    ],

    "philosophical-verse": [
        "The Measure of Things Unseen",
    ],

    "ai-transliteration-interaction": [
        "Psychocinema - Arabic English",
    ],

    "ai-retrospective-commentary": [
        "pixelation-review",
        "Exegesis Textualis",
    ],

    "research-narration": [
        "my-research-frameworks",
    ],

    "archived-ai-exchange": [
        "How Disney Trapped Us in the Past",
    ],

    "dramatic-dialogue": [
        "The Great Debate",
    ],

    "video-explainer": [
        "Beyond TCP IP  Why the 6G Era Demands a  Memory Network  1",
        "768kHz Ultra Hi-Fi Audio... the Size of an MP3？",
        "Bye-Bye FFT： Real-Time Salience Detection with the Marine Algorithm",
        "Building a Digital Organism： The Marine Algorithm and Wave-Based Memory",
        "A New Wave of Intelligence",
        "The Universe That Runs Itself",
    ],

    "probable-video-explainer": [
        "I Found a $700M Glitch on Public Maps",
        "Beyond Vectors",
        "The Boardroom Cartel",
        "The Paradox of Precaution",
        "Beyond LLMs： Building a Conscious Operating System in Rust",
        "RSVP-TARTAN__Cosmic_Roasts_to_Causal_AI",
    ],

    "third-party-podcast": [
        "hayakawas-ladder",
        "semantic-collapse",
    ],

    "literary-reconstruction": [
        "lost-book",
    ],

    "third-party-audiobook": [
        "The Lie of the Discipline of Symbolic Logic",
    ],

    "interactive-ai-experiment": [
        "Hume Capabilities Test",
    ],

    "conversational-overview": [
        "Beyond__Thinking_Out_Loud__Unpacking_AI_s_True_Reasoning_and_the_Future_of_Trustworthy_AI",
        "El Meta-Marco Flyxion_ Unificando Física, Cognición e IA a través de RSVP_2025_08_05",
        "Beyond_Git__Unlocking_Semantic_Infrastructure_and_a_Universal_Computable_Multiverse",
        "التكنولوجيا_لا_تلغي_الصعوبة_بل_تعيد_توزيعها",
        "La_ilusión_del_pensamiento_dual",
    ],

    "expository-prose": [
        "Xenophon",
    ],

    "essay-draft-narration": [
        "spoonful",
    ],

    "essay-reproduction": [
        "The Song That Doesn't End",
    ],
}

lookup = {}

for kind, names in groups.items():
    for name in names:
        key = normalize(name)
        assert key not in lookup, name
        lookup[key] = kind

grok_songs = {
    normalize(name) for name in [
        "Vertical Scaling",
        "Genius, Prodigy, and Talent",
        "Grey Areas",
    ]
}

fields = [
    "content_hash",
    "presentation_type",
    "provenance_status",
    "classification_evidence",
]

records = {}

if output.exists():
    with output.open(encoding="utf-8") as f:
        records = {
            r["content_hash"]: r
            for r in csv.DictReader(f, delimiter="\t")
        }

def add_evidence(record, evidence):
    existing = record["classification_evidence"]

    if evidence not in existing:
        record["classification_evidence"] = "; ".join(
            x for x in (existing, evidence) if x
        )

matched = set()
updated = set()

with manifest.open(encoding="utf-8") as f:
    for r in csv.DictReader(f, delimiter="\t"):
        if r["extension"].lower() != ".txt":
            continue

        key = normalize(r["filename"])

        if key not in lookup:
            continue

        matched.add(key)

        digest = r["blob_sha"]
        kind = lookup[key]

        record = records.setdefault(digest, {
            "content_hash": digest,
            "presentation_type": "unclassified",
            "provenance_status": "unresolved",
            "classification_evidence": "",
        })

        record["presentation_type"] = kind

        add_evidence(
            record,
            "provisional-short-transcript-classification"
        )

        if kind.startswith("third-party-"):
            record["provenance_status"] = "third-party"

        if key in grok_songs:
            record["provenance_status"] = (
                "user-directed-generation"
            )

            add_evidence(
                record,
                "user-confirmed song derived from Grok conversations"
            )

        if digest == "1c601e0849f51d9f1e84921864e501fdecc96c06":
            record["provenance_status"] = (
                "external-critical-reference"
            )

            add_evidence(
                record,
                "verified identical audio under alternative titles"
            )

        if digest not in updated:
            print(kind, r["filename"], sep="\t")

        updated.add(digest)

temporary = output.with_suffix(".tmp")

with temporary.open("w", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(
        records[k] for k in sorted(records)
    )

temporary.replace(output)

print("\nSUMMARY")
print("Matched normalized titles:", len(matched))
print("Updated transcript blobs:", len(updated))
print("Total annotated blobs:", len(records))

counts = Counter(
    r["presentation_type"] for r in records.values()
)

for kind, count in sorted(counts.items()):
    print(f"{count:4d}  {kind}")

print("\nUNMATCHED CLASSIFICATION TITLES")

for key in sorted(set(lookup) - matched):
    print(key)
