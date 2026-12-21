#!/bin/bash
# shellcheck shell=bash

LEGACY_ID='443030 conan-exiles-legacy 24269196 443031 150091534874992432'

verify_game() {
    local path=$1 unexpected
    [[ -d "$path" && ! -L "$path" && ! -L "$path/.hamcult-legacy-install" ]] || return 1
    [[ "$(cat "$path/.hamcult-legacy-install" 2>/dev/null)" == "$LEGACY_ID" ]] || return 1
    [[ ! -e "$path/ConanSandboxServer.sh" && ! -e "$path/ConanSandbox/Binaries/Linux" ]] || return 1
    unexpected=$(find "$path/ConanSandbox/Content/Paks" -type f \( -iname '*.utoc' -o -iname '*.ucas' \) -print -quit) || return 1
    [[ -z "$unexpected" ]] || return 1
    python3 -IS "$RUNTIME/verify_depot.py" "$path" \
        && (cd "$path" && sha256sum --quiet --check --strict "$RUNTIME/legacy-depot.sha256")
}

install_game() {
    local stage="$DATA/.installing" entry available allocated worker progress status
    # Keep root-level installs separate. Restore trusted Legacy saves into an independently verified depot.
    while IFS= read -r -d '' entry; do
        case "$entry" in
            "$DATA/.hamcult-lock"|"$stage"|"$GAME"|"$DATA/backups") ;;
            *) Log ERROR "The Legacy volume contains an unmanaged entry. Use an empty Legacy directory or follow the offline migration guide."; return 1 ;;
        esac
        if [[ -L "$entry" ]]; then
            Log ERROR "The Legacy volume contains a symbolic link at its root"
            return 1
        fi
    done < <(find "$DATA" -mindepth 1 -maxdepth 1 -print0)

    if [[ -e "$GAME" ]]; then
        verify_game "$GAME" || {
            Log ERROR "Installed files do not match the pinned Legacy depot. Stop and follow the recovery guide."
            return 1
        }
        Log OK "Legacy server files verified · build 24269196"
        return 0
    fi
    if [[ "$UPDATE_ON_START" != true ]]; then
        Log ERROR "Legacy is absent and UPDATE_ON_START=false disables its first download"
        return 1
    fi
    mkdir -p "$stage" || return 1
    if [[ -e "$stage/.hamcult-legacy-install" ]] && verify_game "$stage"; then
        mv -T "$stage" "$GAME"
        return
    fi
    if [[ -n "$(find "$stage" -mindepth 1 -maxdepth 1 -print -quit)" ]] \
        && [[ "$(cat "$stage/.hamcult-stage" 2>/dev/null)" != "$LEGACY_ID" ]]; then
        Log ERROR "The interrupted install belongs to a different depot; move .installing out of this volume while stopped"
        return 1
    fi
    printf '%s\n' "$LEGACY_ID" > "$stage/.hamcult-stage" || return 1
    available=$(df --output=avail -B1 "$DATA" | tail -n 1) || return 1
    allocated=$(du -s -B1 "$stage" | cut -f1) || return 1
    if (( available < 500000000 || available + allocated < 5000000000 )); then
        Log ERROR "Need 5 GB for Legacy staging (including data already downloaded) and at least 500 MB free"
        return 1
    fi
    Log UPDATE "Downloading Steam Legacy · app 443030 · Windows depot 443031 · manifest 150091534874992432"
    timeout --foreground --kill-after=10s 30m /depotdownloader/DepotDownloader \
        -app 443030 -branch conan-exiles-legacy -depot 443031 -manifest 150091534874992432 \
        -os windows -osarch 64 -dir "$stage" -validate > "$STATE/steam-install.log" 2>&1 &
    worker=$!
    (
        while sleep 30; do
            progress=$(grep -aoE '^ *[0-9]+(\.[0-9]+)?%' "$STATE/steam-install.log" | tail -n 1)
            Log UPDATE "Legacy Steam download: ${progress:-still working}"
        done
    ) &
    progress=$!
    status=0
    wait "$worker" || status=$?
    kill "$progress" 2>/dev/null || true
    wait "$progress" 2>/dev/null || true
    if (( status != 0 )); then
        Log ERROR "Legacy Steam download failed. Check Steam access and free space; restart to resume the pinned depot."
        grep -aiE 'error|unable|fail|abort|exception' "$STATE/steam-install.log" | tail -n 3 || true
        return 1
    fi
    if ! grep -Fxq "Using app branch: 'conan-exiles-legacy'." "$STATE/steam-install.log" \
        || ! grep -q '^Manifest 150091534874992432 (' "$STATE/steam-install.log" \
        || ! grep -q '^Total downloaded: .* from 1 depots' "$STATE/steam-install.log"; then
        Log ERROR "Steam did not confirm the requested Legacy manifest; install was left staged"
        return 1
    fi
    printf '%s\n' "$LEGACY_ID" > "$stage/.hamcult-legacy-install" || return 1
    if ! verify_game "$stage"; then
        rm -f "$stage/.hamcult-legacy-install"
        Log ERROR "Steam completed but the downloaded files failed verification"
        return 1
    fi
    sync -f "$stage" && mv -T "$stage" "$GAME" && sync -f "$DATA" || return 1
    Log OK "Installed Legacy Steam build 24269196"
}
