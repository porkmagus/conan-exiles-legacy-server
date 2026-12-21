#!/bin/bash
set -eu
# shellcheck source=scripts/functions.sh
source /usr/local/lib/conan-server/functions.sh

fail() { Log ERROR "$1"; exit 1; }

for key in PORT QUERY_PORT RCON_PORT MAX_PLAYERS; do
    if ! [[ "${!key}" =~ ^[1-9][0-9]{0,4}$ && "${!key}" -le 65535 ]]; then
        fail "$key must be a whole number from 1 to 65535"
    fi
done
if [[ "$PORT" == 65535 || "$QUERY_PORT" == "$PORT" || "$QUERY_PORT" == "$((PORT + 1))" ]]; then
    fail "The game, peer and query UDP ports must be distinct"
fi
for key in UPDATE_ON_START MOD_UPDATE_RESTART; do
    if [[ "${!key}" != true && "${!key}" != false ]]; then
        fail "$key must be true or false"
    fi
done
for key in RESTART_WARNING_MINUTES RESTART_INTERVAL_HOURS; do
    [[ "${!key}" =~ ^(0|[1-9][0-9]{0,3})$ ]] || fail "$key must be a whole number from 0 to 9999"
done
[[ "$MAP" =~ ^/Game/[a-zA-Z0-9_/]+$ ]] || fail "MAP must be a full Unreal map path under /Game/"
for key in SERVER_NAME SERVER_PASSWORD ADMIN_PASSWORD RCON_PASSWORD; do
    value="${!key-}"
    if [[ "$value" =~ [[:cntrl:]] || "$value" == *'"'* ]]; then
        fail "$key contains an unsupported control character or double quote"
    fi
done
[[ -d "$DATA" && ! -L "$DATA" && -w "$DATA" ]] || fail "Legacy storage must be writable by PUID:PGID ($PUID:$PGID)"
# shellcheck source=scripts/install.sh
source "$RUNTIME/install.sh"
install_game || exit 1

cd "$GAME"
SAVED="$GAME/ConanSandbox/Saved"
CONFIG="$SAVED/Config/WindowsServer"
MODS_DIR="$GAME/ConanSandbox/Mods"
for path in "$SAVED" "$SAVED/Config" "$CONFIG" "$SAVED/Logs" "$MODS_DIR"; do
    [[ ! -L "$path" ]] || fail "A game data directory is a symbolic link"
done
if [[ -e "$SAVED" ]] && [[ -n "$(find "$SAVED" -maxdepth 1 \( -name 'game_0.db*' -o -name '*.db*' ! -writable \) -print -quit)" ]]; then
    fail "Legacy found an Enhanced world marker or a world file it cannot write"
fi
# Until Workshop handling is available, refuse a modded start without editing the world or modlist.
[[ -z "$MODS" && ! -s "$MODS_DIR/modlist.txt" ]] || fail "Workshop setup is unavailable in this candidate"

umask 077
mkdir -p "$CONFIG"
[[ -w "$SAVED" ]] || fail "The Legacy Saved directory must be writable"
[[ ! -L "$CONFIG/Game.ini" && ! -L "$CONFIG/Engine.ini" && ! -L "$CONFIG/ServerSettings.ini" ]] \
    || fail "An INI file is a symbolic link"
rcon_enabled=0
[[ -z "${RCON_PASSWORD:-}" ]] || rcon_enabled=1
set_ini_value "$CONFIG/Game.ini" RconPlugin RconEnabled "$rcon_enabled"
set_ini_value "$CONFIG/Game.ini" RconPlugin RconPassword "${RCON_PASSWORD:-}"
set_ini_value "$CONFIG/Game.ini" RconPlugin RconPort "$RCON_PORT"
if [[ -n "${ADMIN_PASSWORD:-}" ]]; then
    set_ini_value "$CONFIG/ServerSettings.ini" ServerSettings AdminPassword "$ADMIN_PASSWORD"
fi
set_ini_value "$CONFIG/Engine.ini" OnlineSubsystem ServerPassword "${SERVER_PASSWORD:-}"

export SteamAppId=440900 SteamGameId=440900
export WINEPREFIX=/home/steam/.wine WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99
export WINEARCH=win64
Xvfb :99 -nolisten tcp &
Log START "Launching Legacy · game $PORT, query $QUERY_PORT · map ${MAP##*/}"
touch "$LAUNCHED"
exec wine "$GAME/ConanSandbox/Binaries/Win64/ConanSandboxServer-Win64-Shipping.exe" \
    "$MAP" "-port=$PORT" "-queryport=$QUERY_PORT" "-MaxPlayers=$MAX_PLAYERS" \
    "-ServerName=$SERVER_NAME" -server -log
