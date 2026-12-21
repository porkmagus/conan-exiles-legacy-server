#!/bin/bash
set -eu
# shellcheck source=scripts/functions.sh
source /usr/local/lib/conan-server/functions.sh

Banner
PUID="${PUID:-1000}"
PGID="${PGID:-1000}"
for name in PUID PGID; do
    if ! [[ "${!name}" =~ ^[1-9][0-9]{0,8}$ ]]; then
        Log ERROR "$name must be a positive decimal ID"
        exit 1
    fi
done
if [[ "${WINE:-true}" != true ]]; then
    Log ERROR "Conan Exiles Legacy uses the Windows depot under Wine"
    exit 1
fi

if [[ "$(id -g steam)" != "$PGID" ]]; then
    if getent group "$PGID" >/dev/null || ! groupmod -g "$PGID" steam; then
        Log ERROR "PGID is already allocated or cannot be assigned"
        exit 1
    fi
fi
if [[ "$(id -u steam)" != "$PUID" ]]; then
    if getent passwd "$PUID" >/dev/null || ! usermod -u "$PUID" steam; then
        Log ERROR "PUID is already allocated or cannot be assigned"
        exit 1
    fi
fi

# Docker creates a bind source as root if it is missing. Change ownership only on an empty root-owned
# mount. An existing directory belongs to its operator and must already be writable by the game user.
if [[ -d "$DATA" && ! -L "$DATA" && "$(stat -c %u "$DATA")" == 0 \
    && -z "$(find "$DATA" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    chown --no-dereference "$PUID:$PGID" "$DATA"
fi
install -d -m 0700 -o "$PUID" -g "$PGID" "$STATE"
chown "$PUID:$PGID" /home/steam/runtime
export PUID PGID HOME=/home/steam/runtime
Log INIT "Starting as UID $PUID and GID $PGID"
exec setpriv --reuid "$PUID" --regid "$PGID" --clear-groups --no-new-privs \
    python3 -ES "$RUNTIME/supervise.py"
