#!/bin/bash
# bench/pairs.sh SCRATCH {cold|warm|restart} TRIALS BASELINE_IMAGE CANDIDATE_IMAGE
set -eu
root=$(realpath -m "$1")
scenario=$2
trials=$3
declare -A images=([baseline]="$4" [candidate]="$5")
here=$(dirname "$0")
for trial in $(seq "$trials"); do
    if (( trial % 2 )); then
        order=(baseline candidate)
    else
        order=(candidate baseline)
    fi
    for label in "${order[@]}"; do
        "$here/run.sh" "$root" "$scenario" "$trial" "$label" "${images[$label]}"
    done
done
