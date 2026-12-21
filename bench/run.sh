#!/bin/bash
# One bounded, isolated Docker trial. Never uses or clears an existing server volume.
set -euo pipefail
root=$(realpath -m "$1")
scenario=$2 trial=$3 label=$4 image=$5
[[ "$label" == baseline || "$label" == candidate ]] || exit 2
[[ "$trial" =~ ^[1-9][0-9]*$ ]] || exit 2
if [[ "$scenario" != cold && "$scenario" != warm && "$scenario" != restart ]]; then exit 2; fi
mkdir -p "$root"
if [[ ! -f "$root/.hamcult-bench" ]]; then
    [[ -z "$(find "$root" -mindepth 1 -maxdepth 1 -print -quit)" ]] || {
        echo "Choose an empty benchmark directory" >&2; exit 2;
    }
    touch "$root/.hamcult-bench"
fi
volume=$(mktemp -d "$root/volume.XXXXXXXX")
# Warm and restart run a cold preparation in this trial's own directory first.
name="legacy-bench-${volume##*.}"
artifact="$root/$label-$scenario-$trial"
rcon=$(python3 -c 'import secrets; print(secrets.token_hex(18))')
cleanup() {
    if docker inspect "$name" >/dev/null 2>&1; then
        docker stop -t 180 "$name" >/dev/null || true
        docker logs -t "$name" > "$artifact.log" 2>&1 || true
        docker rm "$name" >/dev/null || true
    fi
}
trap cleanup EXIT
start() {
    docker run -d --name "$name" --memory "${MEMORY:-8g}" --cpus "${CPUS:-3}" \
        -e PUID="$(id -u)" -e PGID="$(id -g)" -e MODS="${MODS:-}" -e RCON_PASSWORD="$rcon" \
        -e SERVER_NAME="$name" --mount "type=bind,src=$volume,dst=/home/steam/server-files" "$image" >/dev/null
}
ready() {
    local end=$((SECONDS + 1800))
    until [[ "$(docker inspect -f '{{.State.Health.Status}}' "$name")" == healthy ]]; do
        [[ "$SECONDS" -lt "$end" ]] || return 1
        [[ "$(docker inspect -f '{{.State.Running}}' "$name")" == true ]] || return 1
        sleep 2
    done
}
began=$SECONDS
start
ready
startup=$((SECONDS - began))
downtime=
if [[ "$scenario" == warm ]]; then
    docker stop -t 180 "$name" >/dev/null
    [[ "$(docker inspect -f '{{.State.ExitCode}}' "$name")" == 0 ]]
    docker logs -t "$name" > "$artifact.preparation.log" 2>&1
    docker rm "$name" >/dev/null
    began=$SECONDS
    start
    ready
    startup=$((SECONDS - began))
elif [[ "$scenario" == restart ]]; then
    began=$SECONDS
    docker restart -t 180 "$name" >/dev/null
    ready
    downtime=$((SECONDS - began))
fi
# Sample Docker's portable cgroup-backed CPU, working memory, networking and block I/O counters.
for _ in $(seq "${SAMPLES:-12}"); do
    docker stats --no-stream --format '{{json .}}' "$name" >> "$artifact.stats.jsonl"
    sleep 10
done
docker stop -t 180 "$name" >/dev/null
result=$(docker inspect -f '{{.State.ExitCode}}' "$name")
digest=$(docker image inspect "$image" -f '{{.Id}}')
printf '%s,%s,%s,%s,%s,%s,%s,%s\n' \
    "$label" "$scenario" "$trial" "$digest" "$startup" "$downtime" "$result" "$volume" | tee -a "$root/results.csv"
[[ "$result" == 0 ]]
