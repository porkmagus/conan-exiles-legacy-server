#!/bin/bash
# Requires a Linux amd64 Docker host. Every test uses its own disposable, unpublished network and mount.
set -euo pipefail
image=$1
evidence=$2
root=$(mktemp -d)
name="legacy-live-${root##*.}"
mkdir -p "$evidence" "$root/volume"
rcon_password=$(python3 -c 'import secrets; print(secrets.token_hex(24))')
bad_password=$(python3 -c 'import secrets; print(secrets.token_hex(24))')
run=vanilla
clean_up() {
    if docker inspect "$name" >/dev/null 2>&1; then
        docker stop -t 180 "$name" >/dev/null || true
        docker logs --timestamps "$name" 2>&1 | sed "s/$rcon_password/[redacted]/g" > "$evidence/$run.log" || true
        docker rm "$name" >/dev/null || true
    fi
}
trap clean_up EXIT
exec > >(tee "$evidence/test.txt") 2>&1
failed=0
start() {
    docker run -d --name "$name" -e PUID="$(id -u)" -e PGID="$(id -g)" -e NO_COLOR=1 \
        -e RCON_PASSWORD="$rcon_password" -e MODS="$1" \
        --mount "type=bind,src=$root/volume,dst=/home/steam/server-files" "$image" >/dev/null
    local until=$((SECONDS + 950))
    while (( SECONDS < until )); do
        [[ "$(docker inspect -f '{{.State.Running}}' "$name")" == true ]] || return 1
        if [[ "$(docker inspect -f '{{.State.Health.Status}}' "$name")" == healthy ]]; then
            echo "$run: real A2S readiness after $SECONDS seconds total"
            docker exec "$name" /usr/local/lib/conan-server/healthcheck.sh
            return
        fi
        logs=$(docker logs "$name" 2>&1)
        if [[ "$logs" == *'Trying again in '* ]]; then return 1; fi
        sleep 3
    done
    return 1
}
stop() {
    docker stop -t 180 "$name" >/dev/null
    code=$(docker inspect -f '{{.State.ExitCode}}' "$name")
    echo "$run: stop status $code"
    if [[ "$code" != 0 ]]; then failed=1; fi
    clean_up
}
saved="$root/volume/game/ConanSandbox/Saved"
start '' || { echo 'Vanilla readiness failed'; exit 1; }
docker exec "$name" ps -eo uid,args | awk -v uid="$(id -u)" '$1 == uid && /ConanSandboxServer-Win64-Shipping.exe/ {found=1} END {exit !found}'
for attempt in $(seq 12); do
    if docker exec "$name" rcon --address 127.0.0.1:25575 --password "$rcon_password" listplayers | grep -F 'Idx | Char name'; then
        break
    fi
    [[ "$attempt" -lt 12 ]] || exit 1
    sleep 2
done
if docker exec "$name" rcon --address 127.0.0.1:25575 --password "$bad_password" listplayers; then exit 1; fi
stop
test -s "$saved/game.db"
printf '\n[LegacyProbe]\nCustomKey=retained\n' >> "$saved/Config/WindowsServer/Game.ini"
run=warm
start '' || { echo 'Warm readiness failed'; exit 1; }
grep -aEq '^CustomKey=retained[[:space:]]*$' "$saved/Config/WindowsServer/Game.ini" \
    || { echo 'Legacy Game.ini lost its custom key on the warm start'; exit 1; }
stop
run=modded
start '880454836,3695456926' || { echo 'Modded readiness failed'; exit 1; }
mapfile -t ordered < "$root/volume/game/ConanSandbox/Mods/modlist.txt"
[[ "${ordered[0]}" == '*880454836\'* && "${ordered[1]}" == '*3695456926\'* ]]
grep -Fq 'AddActiveModControllerClass: /Game/Mods/Pippi/' "$saved/Logs/ConanSandbox.log"
grep -Fq 'AddActiveModControllerClass: /Game/Mods/JaarFishing/' "$saved/Logs/ConanSandbox.log"
stop
archive=$(find "$root/volume/backups" -name 'world-*.tar.gz' -print -quit)
test -n "$archive"
mkdir "$root/restore"
tar -xzf "$archive" -C "$root/restore"
python3 - "$root/restore/game/ConanSandbox/Saved/game.db" <<'PY'
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

with closing(sqlite3.connect(Path(sys.argv[1]).as_uri() + "?mode=ro", uri=True)) as db:
    assert db.execute("PRAGMA quick_check(1)").fetchone() == ("ok",)
print("Restored real Legacy archive to a disposable copy; SQLite quick_check passed")
PY
[[ "$failed" == 0 ]]
