# Audio Inventory

A reproducible inventory of original audio recordings, published audio derivatives, transcripts, transcription revisions, and associated source documents distributed across multiple storage systems and GitHub repositories.

The project reconstructs recording chronology, identifies publication relationships, recovers transcripts, and distinguishes recording identity from filename, transcription, and publication identity.

## Current Inventory

Snapshot: December 14, 2026.

The reconstructed recording population comprises 839 distinct recording families, including 739 surviving original recordings and 100 supplementary families identified through distributed audio publications, timed transcriptions, plain-text transcriptions and historical repository evidence.

| Measurement | Value |
|---|---:|
| Surviving original recordings | 739 |
| Supplementary recording families | 100 |
| Total recording families | 839 |
| Primary representative transcript words | 5,819,119 |
| Supplementary representative transcript words | 642,917 |
| Combined representative transcript words | 6,462,036 |
| Original acoustic duration | 555.71 hours |
| Supplementary representative duration | 63.36 hours |
| Combined representative duration | 619.07 hours |
| Transcript coverage | 839 / 839 |
| Chronological evidence coverage | 839 / 839 |
| Duration evidence coverage | 839 / 839 |
| Earliest chronological evidence | May 11, 2025 |
| Latest chronological evidence | December 14, 2026 |

These measurements describe the currently identified recording population rather than an exhaustive census of all historical recordings.

## Unified Recording Chronology

The [unified recording chronology](inventories/unified-recording-chronology.tsv) integrates the primary and supplementary recording populations into a common analytical inventory while preserving distinctions between recording identity, chronological provenance, duration evidence and representative transcript measurements.

### Chronological Provenance

The unified chronology preserves three principal sources of temporal evidence: embedded media timestamps for 662 recordings, filesystem timestamps for 77 recordings, and historical Git author timestamps for 100 supplementary recording families.

Historical reconstruction across 24 repositories recovered 760 historical events associated with 463 distinct content-addressed artefacts. Every supplementary recording family is represented in the recovered historical evidence.

The earliest surviving original recording has an embedded timestamp of August 4, 2025. Historical reconstruction identifies 22 supplementary recording families with earlier Git timestamps, extending the recoverable chronology to May 11, 2025. This earlier population comprises 101,018 representative transcript words and approximately 10.03 hours of material.

Git timestamps are retained as historical chronological proxies rather than independently verified recording or generation dates.

### Duration Provenance

Duration measurements are derived from original acoustic metadata for 739 recordings, published audio measurements for 23 supplementary recording families, and timed-transcript endpoints for 77 supplementary recording families.

The cumulative duration therefore represents the reconstructed corpus across heterogeneous material representations. It should not be interpreted as an exact measurement of the original generation durations.

### Analytical Inventories

| Inventory | Description |
|---|---|
| [Unified recording chronology](inventories/unified-recording-chronology.tsv) | Integrated recording identities, chronology, duration and transcript measurements |
| [Monthly chronology](analysis/unified-monthly-chronology.tsv) | Monthly aggregation by population, duration and transcript volume |
| [Unified population statistics](analysis/unified-recording-population-statistics.tsv) | Machine-readable aggregate corpus measurements |
| [Supplementary historical chronology](inventories/supplementary-historical-chronology.tsv) | Earliest observed historical timestamps for supplementary recordings |
| [Historical evidence inventory](inventories/supplementary-git-history-events.tsv) | Content-addressed historical Git events |
| [Historical coverage inventory](inventories/supplementary-git-history-coverage.tsv) | Repository-level historical reconstruction coverage |
| [Integrated supplementary durations](inventories/supplementary-integrated-durations.tsv) | Supplementary duration measurements and provenance |
| [Audio-transcript temporal associations](inventories/audio-transcript-temporal-associations.tsv) | Temporal compatibility and discrepancies between published audio and timed transcripts |

## Repository Structure

| Directory | Contents |
|---|---|
| [inventories/](inventories/) | Recording manifests, publication associations, transcript catalogues, classifications, and supplementary clusters |
| [metadata/](metadata/) | Extracted acoustic and container metadata |
| [scripts/](scripts/) | Inventory construction, retrieval, normalization, comparison, and classification procedures |
| [analysis/](analysis/) | Statistical results, similarity measurements, and diagnostic reports |
| [queues/](queues/) | Recording recovery and transcription queues |
| [experiments/](experiments/) | Semantic organization and quantitative corpus experiments |

The representative analytical transcript corpus is included in the public repository. Original audio files, downloaded content-addressed blobs, and extensive intermediate inspection reports are maintained separately.

## Primary Recording Inventory

The primary inventory was constructed from original M4A recordings distributed across two storage systems, Memex and Volsorium.

The chronology uses embedded creation timestamps where available and filesystem modification timestamps otherwise. The timestamp source is retained explicitly because filesystem timestamps do not necessarily establish the original recording date.

Relevant inventories:

- [Combined recording chronology](inventories/combined-chronological.tsv)
- [Encoding inventory](inventories/encoding.tsv)
- [Publication coverage](inventories/publication-coverage.tsv)
- [Derivative matches](inventories/derivative-matches.tsv)
- [Transcript catalogue](inventories/transcript-catalogue.tsv)
- [Canonical transcripts](inventories/canonical-transcripts.tsv)

The primary inventory includes recordings for which transcripts were recovered from existing publications, local archives, or new speech-recognition processing.

## Supplementary Recovery

The supplementary inventory reverses the direction of discovery. Rather than beginning with surviving original recordings, it begins with published audio and transcription artefacts and identifies material not already represented in the primary catalogue.

This procedure accommodates recordings whose original M4A files are unavailable but whose MP3 derivatives, timed transcripts, or plain-text transcripts survive.

Relevant inventories:

- [Reverse publication inventory](inventories/reverse-inventory.tsv)
- [Reverse title groups](inventories/reverse-title-groups.tsv)
- [Supplementary transcript manifest](inventories/reverse-transcript-manifest.tsv)
- [Supplementary classifications](inventories/supplementary-classifications.tsv)
- [Supplementary clusters](inventories/supplementary-clusters.tsv)
- [Supplementary cluster membership](inventories/supplementary-cluster-members.tsv)

Supplementary material includes conversational audio overviews, debates, songs, educational lectures, external talks, synthetic narration, archived AI exchanges, and other presentation formats.

These categories are retained separately to avoid conflating heterogeneous material in aggregate recording counts.

## Identity and Provenance

The inventory distinguishes several related but non-equivalent entities.

| Entity | Interpretation |
|---|---|
| Recording | An underlying acoustic source |
| Audio derivative | A compressed, converted, or otherwise transformed recording |
| Transcription | A textual representation produced from audio |
| Editorial revision | A subsequent modification of transcription text |
| Publication | A particular repository and filesystem location |
| Source document | An associated essay, manuscript, or other underlying material |
| Independent generation | A distinct audio presentation derived from common source material |

Identical filenames do not establish recording identity. Different filenames do not establish recording independence.

Likewise, independently generated presentations of the same source document are not necessarily duplicates.

Content hashes identify particular stored artefacts. Normalized lexical hashes identify equivalent word sequences under a specified normalization procedure. Neither establishes acoustic identity in every case.

## Transcript Comparison

Transcript comparison proceeds through several stages:

1. Content-addressed identification of stored transcript artefacts.
2. Extraction of lexical content from TXT, VTT, and SRT formats.
3. Unicode normalization and case folding.
4. Calculation of normalized lexical hashes.
5. Screening through shared five-word sequences.
6. Word-level sequence comparison.
7. Conservative clustering of highly similar variants.
8. Explicit review of partial transcripts, title collisions, and uncertain associations.

The supplementary clustering procedure uses a minimum pairwise lexical similarity threshold of 0.95, together with presentation-type compatibility.

Every pair within an automatically consolidated cluster must satisfy the threshold. This prevents unrestricted transitive similarity from joining otherwise dissimilar documents.

The threshold is an analytical convention, not a definitive criterion of acoustic identity.

Relevant results:

- [Primary transcript variants](analysis/transcript-variants.tsv)
- [Transcript format comparison](analysis/transcript-format-comparison.tsv)
- [Supplementary comparison against the primary corpus](analysis/supplementary-primary-comparison.tsv)
- [Supplementary variant comparison](analysis/supplementary-variant-comparison.tsv)
- [Supplementary cluster statistics](analysis/supplementary-cluster-statistics.txt)

## Partial Transcriptions and Recording Families

Lexical similarity alone is insufficient to consolidate
transcripts of substantially different lengths. A truncated
transcription may reproduce almost every word of a longer
transcript within its own extent while exhibiting relatively
low symmetric sequence similarity.

The inventory therefore distinguishes symmetric lexical
similarity from directional transcript coverage. These
measurements support the identification of partial
transcriptions, extended transcriptions, and alternate
representations of common recordings.

Three supplementary overview clusters have been identified
as redundant partial representations of recording families
already represented by more complete transcripts.

These clusters remain available for transcription analysis
but are excluded from the independent recording population
and combined representative word count.

See [partial transcript associations](inventories/partial-transcript-associations.tsv).

## Historical Transcript Recovery

Publication artefacts may survive in damaged or incomplete
forms even when earlier structured representations remain
recoverable through repository history.

Historical recovery has identified a supplementary recording
whose published plain-text and timed transcripts contained
corrupted data. An earlier structured speech-recognition
output preserved the recognized text and segment timestamps,
allowing both transcript formats to be reconstructed.

The inventory records the relationship between corrupted
artefacts, historical source representations, and recovered
transcripts. Content identity and recovery provenance are
retained separately.

Relevant inventories:

- [Transcript repairs](inventories/transcript-repairs.tsv)
- [Corrupted transcript lineage](inventories/corrupted-transcript-lineage.tsv)

## Plain-Text Publication Discovery

Recordings may survive exclusively as plain-text
transcriptions, without corresponding audio files or timed
transcripts in the current publication tree.

Additional discovery procedures therefore examine
unclassified text publications, repository provenance,
filename evidence, lexical content, and consolidated
transcript archives.

Filename and repository characteristics are used to
prioritize investigation rather than to establish recording
identity or authorship.

Three successive content-inspection investigations account
for 58 retained transcript blobs, including 40 conversational
overview variants and 18 other textual or acoustic
presentation artefacts.

The conversational variants reconcile with existing
recording families rather than expanding the current
recording population.

Non-conversational material includes written-document
derivatives, musical compositions, instrumental videos,
audio effects, and spurious speech-recognition outputs.

Relevant inventories:

- [TXT-only classifications](inventories/txt-only-classifications.tsv)
- [TXT-only recording aliases](inventories/txt-only-recording-aliases.tsv)
- [Consolidated transcript classifications](inventories/consolidated-transcript-classifications.tsv)
- [Consolidated transcript aliases](inventories/consolidated-transcript-aliases.tsv)
- [Consolidated residual classifications](inventories/consolidated-residual-classifications.tsv)
- [Consolidated residual aliases](inventories/consolidated-residual-aliases.tsv)

## Consolidated Archive Accounting

The consolidated transcript archive is examined independently
of filename-based discovery priorities.

The closure procedure compares distinct transcript content
identifiers against existing catalogues, classifications,
lexical comparisons, and documented recovery relationships.

This establishes whether each consolidated transcript blob
has an explicit accounting relationship within the captured
publication inventory.

Content-hash accounting does not establish that every
underlying recording has been recovered, that every
transcription is accurate, or that all publication
repositories have been exhaustively investigated.

Identical short transcription fragments may originate from
unrelated recordings. Content-addressed storage therefore
does not eliminate the need to preserve publication-level
provenance.

Relevant results:

- [Consolidated transcript closure](inventories/consolidated-transcript-closure.tsv)
- [Closure statistics](analysis/consolidated-transcript-closure-statistics.txt)

## Transcription Revisions

Multiple surviving transcriptions may represent independent speech-recognition passes, different model configurations, spelling corrections, editorial revisions, or incomplete transcription.

Filename suffixes such as `-large` and `.old` provide provisional evidence of transcription configuration or revision history, but do not independently establish either.

The revision analysis measures isolated substitutions, insertions, deletions, substantial local differences, and differences concentrated near transcript endings.

Relevant results:

- [Revision comparison](analysis/supplementary-revision-comparison.tsv)
- [Revision statistics](analysis/supplementary-revision-statistics.txt)

Pairwise lexical differences are not equivalent to word error rates because an independently verified reference transcription is not available for every recording.

## Encoding Provenance

The acoustic metadata reveals a transition in the encoding characteristics of the original recording collection during November 2026.

Earlier recordings predominantly use stereo AAC encoding at approximately 256 kbps, whereas later recordings predominantly use mono AAC encoding at approximately 96 kbps.

The transition is also associated with changes in the availability of embedded creation timestamps.

These observations describe the surviving files. They do not establish the precise deployment date or internal implementation of the recording-generation service.

See [encoding provenance](analysis/encoding-provenance.md).

## Representative Transcript Corpus

The repository includes the complete representative transcript
population used in the semantic organization experiments.

| Collection | Transcripts | Lexical words |
|---|---:|---:|
| [Primary transcripts](corpus/text/) | 739 | 5,819,119 |
| [Supplementary transcripts](corpus/supplementary/) | 100 | 642,917 |
| Total | 839 | 6,462,036 |

The complete collection occupies approximately 40 MiB of
uncompressed filesystem storage and approximately 14 MiB
when compressed as a gzip archive.

Transcripts are identified by recording-family identifiers
rather than publication filenames. Titles, chronological
evidence, source locations, lexical hashes, and analytical
content hashes are preserved in the
[experimental population manifest](experiments/semantic-organization/inventories/population.tsv).

These texts are representative analytical transcriptions,
not independently verified verbatim reference transcriptions.
Redundant variants and partial transcriptions remain
documented through the associated provenance inventories.

## Semantic Organization of the Recording Corpus

The reconstructed recording population supports an independent
investigation of lexical specialization, semantic proximity,
internal thematic heterogeneity, and sequential discourse
organization.

The experiment operates directly on representative transcripts
rather than generated abstracts, manuscript classifications,
repository names, or predefined subject categories.

### Experimental Population

| Measurement | Value |
|---|---:|
| Recording families | 839 |
| Representative lexical words | 6,462,036 |
| Whitespace-delimited words | 6,305,942 |
| Recording-level embeddings | 839 |
| Sequential segment embeddings | 12,719 |
| Embedding dimensions | 768 |
| Nominal segment length | 512 words |
| Mean segments per recording | 15.160 |
| Mean semantic dispersion | 0.114039 |
| Adaptive segment subdivisions | 29 |
| Recordings requiring subdivision | 8 |

Every analytical transcript was verified against its registered
content and lexical identifiers before embedding. The segment
inventory accounts for all 6,305,942 whitespace-delimited words.

The distinction between lexical and whitespace-delimited word
counts reflects different tokenization conventions rather than
missing transcript material.

### Lexical Topic Decomposition

Lexical organization is investigated through TF-IDF
representations of unigram and bigram frequencies followed by
non-negative matrix factorization.

Five topic resolutions are examined: 8, 12, 16, 24, and 32.

The resulting topic mixtures identify broad disciplinary
concentrations alongside more specialized theoretical
programmes. Topic assignments are derived from transcript
content without incorporating recording titles as features.

### Neural Semantic Representation

Semantic embeddings are generated locally using
`nomic-embed-text`, producing normalized vectors with
768 dimensions.

Each transcript is partitioned into consecutive,
non-overlapping segments of up to 512 whitespace-delimited
words. Recording-level representations are constructed
through normalized, length-weighted averaging of segment
embeddings.

Automatic input truncation is disabled. Segments exceeding
the model context limit are recursively subdivided and
recombined through normalized, length-weighted averaging.

This procedure was required for 29 segments across eight
recordings. The exceptional subdivisions are retained in
a separate provenance inventory.

A recombined embedding is not assumed to be mathematically
equivalent to a direct embedding of the concatenated text.

The final numerical representations are included in the
repository as NumPy arrays:

| Array | Shape | Storage |
|---|---:|---:|
| [Recording centroids](experiments/semantic-organization/embeddings/recording-centroids.npy) | 839 x 768 | 2.46 MiB |
| [Segment embeddings](experiments/semantic-organization/embeddings/segment-embeddings.npy) | 12,719 x 768 | 37.26 MiB |

Array rows correspond to the ordered recording and segment
inventories. These representations permit downstream semantic
analysis without regenerating embeddings or accessing the
original acoustic recordings.

Intermediate embedding checkpoints are excluded from the
public repository.

### Cross-Representational Classification

Recording-level semantic vectors are partitioned through
K-means clustering at the same five resolutions used in
the lexical topic experiment.

Agreement between lexical and neural classifications is
measured using adjusted Rand index (ARI), adjusted mutual
information (AMI), and normalized mutual information (NMI).

| Clusters | Cosine silhouette | ARI | AMI | NMI |
|---:|---:|---:|---:|---:|
| 8 | 0.1119 | 0.3990 | 0.5041 | 0.5121 |
| 12 | 0.1226 | 0.4195 | 0.5507 | 0.5652 |
| 16 | 0.1096 | 0.2942 | 0.5015 | 0.5282 |
| 24 | 0.0997 | 0.2771 | 0.5002 | 0.5533 |
| 32 | 0.1103 | 0.3145 | 0.5261 | 0.5996 |

The twelve-cluster resolution maximizes cosine silhouette,
adjusted Rand index, and adjusted mutual information among
the examined resolutions.

The comparatively modest silhouette scores do not support
an interpretation of the corpus as a collection of sharply
separated semantic categories.

Nevertheless, agreement between the lexical and neural
partitions persists across all five resolutions.

Neither representation is treated as an independently
established ground-truth taxonomy.

### Sequential Semantic Organization

Recording-level centroids preserve aggregate semantic
properties while discarding the ordering of their
constituent passages.

Sequential organization is investigated by comparing
observed adjacent-segment cosine similarity with its
exact expectation under random permutation of the same
segments.

The experiment includes 831 recordings containing at least
four segments. Eight shorter recordings are excluded from
this particular analysis without being removed from the
underlying recording population.

| Segment lag | Mean similarity excess | Eligible recordings |
|---:|---:|---:|
| 1 | +0.037077 | 831 |
| 2 | +0.006454 | 831 |
| 3 | -0.002189 | 831 |
| 4 | -0.006072 | 823 |
| 5 | -0.008138 | 800 |
| 6 | -0.008911 | 785 |
| 7 | -0.010717 | 768 |
| 8 | -0.010090 | 745 |

The observed lag profile exhibits positive local semantic
continuity and rapid attenuation of similarity excess
with increasing segment separation.

The permutation experiment evaluates 2,000 randomized
segment sequences per eligible recording, comprising
1,662,000 randomized sequences across the corpus.

| Sequential measurement | Result |
|---|---:|
| Eligible recordings | 831 |
| Mean sequential coherence excess | +0.037077 |
| Positive coherence excess | 821 (98.80%) |
| Negative coherence excess | 10 (1.20%) |
| Zero coherence excess | 0 (0.00%) |
| Monte Carlo significance before correction | 753 (90.61%) |
| Monte Carlo significance after FDR correction | 748 (90.01%) |
| Maximum coherence excess | +0.111540 |
| Minimum coherence excess | -0.008990 |

Statistical significance is evaluated against a
within-recording permutation null model, with
Benjamini-Hochberg correction across eligible recordings.

The results establish widespread sequential dependence
under the selected semantic representation and permutation
null model. They do not independently establish logical
validity, argumentative quality, or conceptual novelty.


Negative lag excesses must be interpreted relative to
the within-recording baseline. The pair-count-weighted
sum of lag excesses is necessarily zero.

Longer-distance measurements also involve progressively
smaller recording populations, limiting direct comparisons
across the complete lag profile.

These measurements concern the organization of the
recorded discourse rather than directly establishing the
organization of its underlying source documents.

### Experimental Inventories and Results

| Resource | Description |
|---|---|
| [Experimental population](experiments/semantic-organization/inventories/population.tsv) | Verified transcript identities and analytical provenance |
| [Embedding recordings](experiments/semantic-organization/inventories/embedding-recordings.tsv) | Recording-level semantic measurements |
| [Embedding segments](experiments/semantic-organization/inventories/embedding-segments.tsv) | Ordered segment identifiers and word offsets |
| [Embedding configuration](experiments/semantic-organization/embeddings/configuration.json) | Model and segmentation parameters |
| [Adaptive subdivision policy](experiments/semantic-organization/embeddings/adaptive-policy.json) | Context-limit handling and recombination |
| [Subdivision inventory](experiments/semantic-organization/inventories/embedding-subdivisions.jsonl) | Exceptional segment representations |
| [Embedding statistics](experiments/semantic-organization/results/embedding-statistics.json) | Aggregate embedding measurements |
| [Lexical topics, 12 components](experiments/semantic-organization/results/lexical-topics-12.json) | Coarse lexical topic decomposition |
| [Lexical topics, 32 components](experiments/semantic-organization/results/lexical-topics-32.json) | Fine-grained lexical topic decomposition |
| [Semantic clusters, 12 components](experiments/semantic-organization/results/semantic-clusters-12.json) | Recording-level semantic classification |
| [Clustering comparison](experiments/semantic-organization/results/semantic-clustering-summary.tsv) | Cross-representational agreement |
| [Sequential coherence](experiments/semantic-organization/results/sequential-coherence.tsv) | Recording-level permutation experiments |
| [Sequential coherence summary](experiments/semantic-organization/results/sequential-coherence-summary.json) | Aggregate sequential measurements |
| [Semantic lag profiles](experiments/semantic-organization/results/semantic-lag-profile.tsv) | Distance-dependent semantic similarity |
| [Experimental scripts](experiments/semantic-organization/scripts/) | Reproducible analytical procedures |

### Analytical Limitations

The experiments use a single neural embedding model,
a provisional segmentation length, and a finite set of
clustering resolutions.

Language-dependent tokenization and embedding quality,
transcription artefacts, recurrent conversational
conventions, and differences in recording duration may
influence the resulting measurements.

Dominant lexical topic assignments also reduce overlapping
topic mixtures to discrete categories for comparison with
semantic partitions.

The results constitute an initial descriptive baseline
rather than a definitive classification of the corpus.

## Reproducibility

The scripts use Python, Git, the GitHub CLI, FFmpeg, FFprobe, and Whisper where applicable.

Semantic organization experiments additionally use NumPy, scikit-learn, Ollama, and the Nomic embedding model.

Inventory construction and analysis are separated from the underlying media storage. Consequently, metadata and previously calculated analytical results can be inspected without downloading the original recordings.

Full reconstruction requires access to the relevant source repositories, local recording collections, and content-addressed transcript storage.

Some source material may become unavailable over time. The manifests preserve content identifiers and publication locations so that missing artefacts can be distinguished from unrecorded artefacts.

## Outstanding Work

The identified population of 839 recording families has complete transcript, chronological and duration evidence coverage. Further investigation concerns the expansion, verification and analytical interpretation of this population.

### Recording-to-Document Concordance

Association of recording families with underlying essays, manuscripts and other source documents, including recordings derived from multiple documents and independent generations concerning common subject matter.

### Historical Verification

Extension of historical publication reconstruction to the primary recording population, examination of superseded historical artefacts, and reconciliation of discrepancies among embedded timestamps, filesystem timestamps, filename annotations and Git history.

### Acoustic and Transcription Alignment

Investigation of playback-speed transformations, temporal discrepancies between audio derivatives and timed transcriptions, transcription completeness and editorial revisions.

### Continued Archival Discovery

Identification of additional recordings preserved exclusively through historical publications, plain-text transcriptions or previously unexamined storage locations.

### Analytical Reproducibility

Consolidation of normalization procedures, preservation of recovered transcript artefacts, and reproducible construction of recording-to-document relationships and longitudinal corpus measurements.

## Scope

This repository catalogues relationships among recordings, documents, and publication artefacts. Inclusion does not imply common authorship, ownership, or endorsement.

Third-party material and uncertain provenance are identified separately where sufficient evidence is available.

Inventory statistics are revised as additional artefacts are recovered and relationships are resolved.
