#!/bin/bash
set -euo pipefail
image=$1

docker run --rm --network none --entrypoint bash "$image" -ec '
    test "$(dpkg-query -W winehq-stable | cut -f2)" = "11.0.0.0~resolute-1"
    test -z "$(dpkg --print-foreign-architectures)"
    wine --version | grep -q "^wine-11\.0"
    /depotdownloader/DepotDownloader --version | grep -q "3\.4\.0"
    rcon --version | grep -q "0\.10\.3"
    test "$(stat -c %u /usr/local/lib/conan-server/init.sh)" = 0
    test "$(getent passwd steam | cut -d : -f 6)" = /home/steam/runtime
'
if docker run --rm --network none -e PUID=0 "$image"; then
    echo "Root UID was accepted" >&2
    exit 1
fi
if docker run --rm --network none -e PGID=1 "$image"; then
    echo "An occupied GID was accepted" >&2
    exit 1
fi

root=$(mktemp -d)
container="legacy-fixture-${root##*.}"
cleanup() {
    docker rm -f "$container" >/dev/null 2>&1 || true
}
trap cleanup EXIT
mkdir "$root/volume"
printf 'mixed\n' > "$root/volume/ConanSandboxServer.exe"
docker run -d --name "$container" --network none -e PUID="$(id -u)" -e PGID="$(id -g)" \
    --mount "type=bind,src=$root/volume,dst=/home/steam/server-files" "$image" >/dev/null
for _ in $(seq 20); do
    if docker logs "$container" 2>&1 | grep -Fq 'contains an unmanaged entry'; then break; fi
    sleep 1
done
logs=$(docker logs "$container" 2>&1)
grep -Fq 'contains an unmanaged entry' <<< "$logs"
grep -Fq "Starting as UID $(id -u) and GID $(id -g)" <<< "$logs"
test "$(cat "$root/volume/ConanSandboxServer.exe")" = mixed
test ! -d "$root/volume/game"
docker stop -t 10 "$container" >/dev/null
test "$(docker inspect -f '{{.State.ExitCode}}' "$container")" = 0
