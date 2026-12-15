import csv
import re
import unicodedata
from pathlib import Path
from collections import Counter

def normalize(name):
    name = unicodedata.normalize("NFKC", name)
    return " ".join(name.casefold().split())

def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

youtube_id = re.compile(
    r"\[([A-Za-z0-9_-]{11})\]"
    r"(?:\.[a-zA-Z-]+)?\.txt$"
)

confirmed_titles = {
    "codex": [
        "How Positive Thinking Will Set You Free & Help You Achieve Massive Success in Life.txt",
        "How To Be Happy Alone_ The Ultimate Guide On How To Become a Happy and Confident Single, Starting Today.txt",
        "How To Make A Living With Your Writing Books, Blogging and More.txt",
        "How To be Anonymous Online.txt",
        "How to Become a People Magnet by Marc Reklau.txt",
        "How to Get Rich Using Airbnb.txt",
        "How to Learn French in a Year.txt",
        "How to Make a Website for Beginners.txt",
        "Is Your Wi-Fi Free Wi-Fi.txt",
        "Why Does My Book Not Sell_ 20 Simple Fixes.txt",
        "Why I Am Not A Christian.txt",
        "Why I Am Not a Christian - Richard Carrier.txt",
    ],
    "pacer": [
        "How AI Will Impact Politics & Society in 2024-sardonic.txt",
    ],
    "transcripts": [
        "Sam Altman_ OpenAI CEO on GPT-4, ChatGPT, and the Future of AI _ Lex Fridman Podcast #367.txt",
    ],
}

confirmed = {
    (repo.casefold(), normalize(name))
    for repo, names in confirmed_titles.items()
    for name in names
}

rows = read("inventories/txt-only-active.tsv")

annotations = {}

for r in rows:
    repo = r["repository"].split("/")[-1].casefold()
    name = r["filename"]
    normalized = normalize(name)
    sha = r["blob_sha"]

    status = None
    evidence = None

    if (repo, normalized) in confirmed:
        status = "confirmed-external"
        evidence = "Collection owner identifies external material"

    elif normalized == "how to host a game.txt":
        status = "confirmed-external"
        evidence = "Collection owner identifies external material"

    elif youtube_id.search(name):
        status = "probable-external-youtube"
        evidence = "YouTube identifier in transcript filename"

    elif (
        repo == "human"
        and re.match(r"^\d{8}\s*-\s*", name)
        and (
            "podcast" in normalized
            or "andrea hiott" in normalized
        )
    ):
        status = "probable-external-podcast"
        evidence = "Date-prefixed external podcast naming convention"

    if status:
        previous = annotations.get(sha)

        if previous and previous["provenance_status"] == "confirmed-external":
            continue

        annotations[sha] = {
            "content_hash": sha,
            "repository": r["repository"],
            "source_path": r["path"],
            "filename": name,
            "provenance_status": status,
            "evidence": evidence,
        }

output = Path("inventories/txt-only-external-sources.tsv")

fields = [
    "content_hash",
    "repository",
    "source_path",
    "filename",
    "provenance_status",
    "evidence",
]

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=fields, delimiter="\t"
    )
    writer.writeheader()
    writer.writerows(
        sorted(
            annotations.values(),
            key=lambda r: (
                r["repository"],
                r["source_path"],
            ),
        )
    )

print("EXTERNAL SOURCE SCREENING")
print("=" * 72)

for status, count in Counter(
    r["provenance_status"]
    for r in annotations.values()
).most_common():
    print(f"{count:6d}  {status}")

print("\nTotal distinct external candidates:",
      len(annotations))

print("\nREPOSITORY DISTRIBUTION")

for repo, count in Counter(
    r["repository"]
    for r in annotations.values()
).most_common():
    print(f"{count:6d}  {repo}")

print("\nOutput:", output)
