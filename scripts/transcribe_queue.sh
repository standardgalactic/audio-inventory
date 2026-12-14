#!/usr/bin/env bash
set -euo pipefail

queue="${1:-queues/memex-whisper.txt}"
out="${2:-$HOME/audio-transcription/memex}"
source="${3:-$HOME}"

mkdir -p "$out"

files=()

while IFS= read -r file; do
    [[ -z "$file" ]] && continue

    stem="${file%.m4a}"
    complete=true

    for ext in txt vtt; do
        if [[ ! -s "$out/$stem.$ext" ]]; then
            complete=false
        fi
    done

    if [[ "$complete" == true ]]; then
        echo "Already completed: $file"
        continue
    fi

    if [[ ! -f "$source/$file" ]]; then
        echo "Missing original: $file" >&2
        exit 1
    fi

    files+=("$source/$file")
    echo "Queued: $file"

done < "$queue"

if (( ${#files[@]} == 0 )); then
    echo "All recordings already transcribed."
    exit 0
fi

echo "Transcribing ${#files[@]} recordings"

python3 scripts/whisper_fp16.py "${files[@]}" \
    --model large-v3-turbo \
    --device cuda \
    --language en \
    --task transcribe \
    --fp16 True \
    --output_format all \
    --output_dir "$out" \
    --verbose False

for file in "${files[@]}"; do
    stem="$(basename "${file%.m4a}")"

    if [[ -s "$out/$stem.txt" && -s "$out/$stem.vtt" ]]; then
        rm -f -- "$out/$stem.json" \
                 "$out/$stem.tsv" \
                 "$out/$stem.srt"
    fi
done
