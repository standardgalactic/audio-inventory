import csv
from pathlib import Path

def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))

primary = read("inventories/canonical-transcripts.tsv")
clusters = read("inventories/supplementary-clusters.tsv")
partials = read("inventories/partial-transcript-associations.tsv")

cluster_ids = {r["cluster_id"] for r in clusters}

for r in partials:
    assert r["cluster_id"] in cluster_ids, r
    assert r["preferred_cluster_id"] in cluster_ids, r

excluded = {
    r["cluster_id"]
    for r in partials
    if r["relationship"] == "partial-transcript"
}

overviews = [
    r for r in clusters
    if (
        "conversational-overview" in r["presentation_types"]
        or "debate" in r["presentation_types"]
    )
]

families = [
    r for r in overviews
    if r["cluster_id"] not in excluded
]

primary_words = sum(
    int(r["word_count"]) for r in primary
)

supplementary_words = sum(
    int(r["representative_words"]) for r in families
)

duration_hours = sum(
    float(r["duration_seconds"]) for r in primary
) / 3600

stats = {
    "primary_recordings": len(primary),
    "primary_duration_hours": round(duration_hours, 2),
    "supplementary_analytical_clusters": len(clusters),
    "overview_debate_clusters": len(overviews),
    "redundant_partial_overview_clusters":
        len(overviews) - len(families),
    "supplementary_overview_families": len(families),
    "combined_recording_population":
        len(primary) + len(families),
    "primary_words": primary_words,
    "supplementary_words": supplementary_words,
    "combined_words": primary_words + supplementary_words,
}

output = Path("analysis/recording-population-statistics.tsv")

with output.open("w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f, delimiter="\t")
    writer.writerow(["metric", "value"])
    writer.writerows(stats.items())

for key, value in stats.items():
    print(f"{key.replace('_', ' ').capitalize()}: {value:,}")

print("\nOutput:", output)
