# Legacy acceptance matrix

The checks below record the evidence from [Legacy PR #1](https://github.com/porkmagus/conan-exiles-legacy-server/pull/1) and the remaining deployment checks.

| # | Required check | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Exact identity, clean acquisition, wrong edition refusal and matching client | **PASS** | Anonymous pinned Windows depot completed in Windows and Wine. Installer fingerprints and inventories verify reused files. Image smoke rejects unmanaged edition data. A Legacy client joined via LAN. [Acquisition](acquisition.md) · [Linux](linux.md) |
| 2 | Wine image, dependencies, non-root, UID/GID, mounts, naming and Compose | **PASS** | Hosted build and dependency smoke passed. UID 1000 ran the real game, an alternate UID/GID bootstrap passed, and Compose v2.39.4 read the Arcane-created project. [Linux](linux.md) |
| 3 | First boot, actual A2S, authenticated RCON and client join | **PASS** | Real Windows and Wine A2S and RCON; owner joined the Arcane game through LAN direct connect. [Runtime](runtime.md) · [Linux](linux.md) |
| 3 | Server browser listing from another network | **BLOCKED** | The existing router and live deployments were outside scope. The LAN query and direct join were verified separately. |
| 4 | Vanilla world, persistence, custom INI and confirmed stop | **PASS** | The disposable Arcane world passed SQLite validation, saved one character at stop, loaded it on restart, and preserved a custom key. Hosted vanilla and warm stops also returned 0. [Linux](linux.md) |
| 5 | Real Legacy multi-mod installation and load order | **PASS** | Pippi and Exiles Fishing Legacy both mounted on Windows and Wine. The staged Wine lists retained the requested order. [Runtime](runtime.md) · [Hosted output](hosted-real-game.txt) |
| 5 | Changed mod, cache reuse, removal, failed or truncated PAK | **PASS** (fixtures) | State tests cover these paths, including a failed updated download with intact previous content. No live publisher-side Workshop update was induced. |
| 6 | Real backup, archive restore and malformed/space faults | **PASS** | Hosted Wine made a pre-mod archive and restored it to an isolated directory with SQLite quick_check. Fixture tests cover insufficient space, a malformed DB and unchanged-world skip. [Hosted output](hosted-real-game.txt) |
| 7 | Stop during download and after ready; unconfirmed stop, crash backoff and cleanup | **PASS** (partial) | A real downloader process was interrupted in a disconnected sandbox and stopped with status 0, leaving its staging marker. Real Wine stops were confirmed. Crash and unconfirmed exit handling require another practical fault run. [Linux](linux.md) |
| 8 | Restart timing, empty/occupied and RCON errors, mod warning and suppression | **PASS** (fixtures) | A controlled clock exercises the real watchdog's timing and broadcasts. Real RCON supplied both empty and occupied observations. Automatic restarts were not deliberately induced during the client run. |
| 9 | Legacy samples, replay, fatal and bounded output | **PASS** | Real Legacy excerpt and sustained replay, plus synthetic fatal/rotation/privacy cases and a live reader sample. Mod references are reported as leads. [Runtime](runtime.md) · [Linux](linux.md) |
| 10 | Paired real Legacy performance | **BLOCKED** | The original Wine baseline was built and a warm pairing was staged from one pinned Legacy depot. See the benchmark results after measurement. |
| 11 | PR CI, local digest/tag rehearsal and artifact promotion | **PASS** | Hosted validation and real-game CI passed. Local registry verified both release tags point to the tested image; promotion permissions and stale-main checks are present. [Hosted CI](https://github.com/porkmagus/conan-exiles-legacy-server/actions/runs/50767877935) |
| 11 | GHCR publication and anonymous pull | **PASS** | The first release published `:latest`, `:wine`, and its versioned tag at the same digest. An anonymous `docker compose pull` verified revision `6ed10b4` on Linux amd64. [Publish run](https://github.com/porkmagus/conan-exiles-legacy-server/actions/runs/50817225775) |
| 12 | One Compose, Arcane editor deployment and isolated cohosting ports | **PASS** | Compose v2.39.4 rendered the Arcane-created stack and inspected it running healthy. Arcane v3.4.2 deployed to server2 using the environment editor. Host port bindings and isolation passed. Enhanced stayed in its existing environment. [Linux](linux.md) |
| 12 | Run both game editions together on one host | **BLOCKED** | Default mappings and storage isolation were reviewed. The existing Enhanced deployment remained on its original host. |
| 2 | Native Linux and cross-runtime config copying | **NOT APPLICABLE** | The Legacy Linux manifest is empty. |

## Reproduce the checks

```sh
python3 .github/scripts/state-test.py
python3 .github/scripts/gamelog-test.py
shellcheck -x --severity=warning scripts/*.sh .github/scripts/*.sh bench/*.sh
docker compose config --quiet
docker build --platform linux/amd64 -t hamcult-legacy:local .
.github/scripts/smoke.sh hamcult-legacy:local
.github/scripts/full-game.sh hamcult-legacy:local ./legacy-test-evidence
```

Copy `.env.example` to `.env` before the Compose command. The state and log runners passed locally on Windows and on GitHub Actions. ShellCheck, Actionlint, shell syntax and the Compose snippet check passed. The real-game suite allocates fresh storage, leaves all game ports unpublished and uses temporary credentials. CI runs the image and fixture checks on pull requests. A maintainer can select real-game validation with the same-repository pull request checkbox or the manual workflow's `full_game` input.

Follow the [release smoke checks](../installation.md#release-smoke-checks) after publication.
