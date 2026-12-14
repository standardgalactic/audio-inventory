
## Precise characterization of the encoding transition

All 672 recordings belonging to the earlier Google
encoding regime share the following configuration:

    Codec: AAC-LC
    Sampling frequency: 44100 Hz
    Channels: 2
    Channel layout: stereo
    Container bitrate: approximately 257-258 kbps
    Embedded creation timestamp: present

All 76 recordings belonging to the later Google
encoding regime share the following configuration:

    Codec: AAC-LC
    Sampling frequency: 44100 Hz
    Channels: 1
    Channel layout: mono
    Container bitrate: approximately 97-98 kbps
    Embedded creation timestamp: absent

The latest observed recording in the earlier regime is:

    2026-11-12T13:48:18.000000Z
    Why_Systems_Keep_Manufacturing_Bad_Actors.m4a

The earliest observed recording in the later regime is:

    2026-11-13T11:32:33.327220Z
    How_Local_Training_Warps_Global_AI.m4a

The observed timestamps are separated by approximately
21 hours and 44 minutes. The former is an embedded
creation timestamp, whereas the latter is a filesystem
modification timestamp. Consequently, this interval
does not establish the precise deployment time of
the encoding transition.

No exceptions to the association between Google encoding
regime and timestamp availability were observed among
the 748 Google-encoded recordings.

## Exceptional recording

One recording differs from both Google encoding regimes:

    Why_AI_Safety_Requires_Epistemic_Overlap.m4a
    Filesystem date: 2026-10-04
    Encoder: Lavf60.16.100
    Codec: AAC-LC
    Sampling frequency: 44100 Hz
    Channels: 2
    Channel layout: stereo
    Container bitrate: approximately 196 kbps
    Embedded creation timestamp: absent

This recording appears to have undergone an alternative
container-writing or encoding process. Its precise
transformation history remains undetermined.

## Preservation implications

The encoding transition preserves the codec family and
sampling frequency while eliminating channel separation
and embedded temporal provenance.

The preservation of linguistic intelligibility has not
been independently measured.

This distinction illustrates how an encoding transformation
can preserve an artefact's principal consumption utility
while reducing its suitability for subsequent archival,
historical and provenance-sensitive operations.
