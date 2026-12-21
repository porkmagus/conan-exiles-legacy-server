# Legacy acceptance matrix

**Release gate open.** Only publish after the owner reviews the remaining practical checks and authorizes release. Native Windows evidence and fixture runs establish specific behaviors below. Full candidate evidence comes from the isolated Wine run and actual Legacy clients.

| # | Required check | Status | Evidence or remaining work |
| --- | --- | --- | --- |
| 1 | Exact Legacy identity and clean download | **PASS** | Anonymous direct Steam acquisition, pinned Windows manifest and executable fingerprint. [Acquisition](acquisition.md) |
| 1 | Matching client direct join; incorrect depot rejected in candidate | **BLOCKED** | Client join requires interactive validation. Candidate refuses unmanaged directories and mismatched hashes. Container smoke runs separately. |
| 2 | Wine image, dependencies, ownership and Compose | **BLOCKED** | Local host lacks Docker Engine. Hosted CI builds, runs its dependency and privilege checks, and verifies Compose and README equivalence. |
| 3 | Actual Windows server first boot, A2S and RCON | **PASS** | Two real Windows A2S responses and official CLI authentication checks. [Runtime probe](runtime.md) |
| 3 | Wine A2S/RCON, client and browser | **BLOCKED** | Run hosted isolated Wine tests, then verify real direct join and external listing on an authorized staging host. |
| 4 | World creation, persistence, INI preservation and save | **BLOCKED** | Real native Windows world created and closed, synthetic SQLite restore and candidate custom-key test. Need a confirmed Wine stop, restart and persisted player progress on a copy. |
| 5 | Known Legacy mods and multi-mod load order | **PASS** | Both verified Workshop items mounted and registered in order in the real Windows server. [Runtime](runtime.md) |
| 5 | Mod staging, cache, removal, failed or truncated PAK | **PASS** (fixtures) | `.github/scripts/state-test.py` exercises ordering, unchanged cache, updates, removal and failed damaged or incompatible content. Repeat on Wine with real content before release. |
| 6 | Backup, restore, corrupt DB, low space | **PASS** (fixtures) | SQLite world in state suite with archive extract, insufficient-space and corrupt source tests. Stopped real copies still need a restore rehearsal. |
| 7 | Stop mid-work, ready stop, crash, cleanup and status | **BLOCKED** | Windows console Ctrl-C produced observed shutdown logs. Pending sustained Windows-on-Wine cancellation and crash tests. |
| 8 | Scheduled and mod-update restart with warnings and suppression | **BLOCKED** | Fixture verifies the exact positive empty RCON reply and failed mod fallback. Live schedule, warning and restart timing remain open. |
| 9 | Real Legacy logs, replay, degradation and overhead | **PASS** (fixtures/replay) | [Redacted Windows samples and replay](runtime.md). Paired live overhead and process failure in Wine still need evidence. |
| 10 | Comparable paired real Legacy benchmarks | **BLOCKED** | Harness exists. The old repository default could fetch Enhanced and is not a valid real baseline on the current Steam app. Qualify a pinned Legacy baseline before running pairs. |
| 11 | PR CI, registry rehearsal and exact promotion | **BLOCKED** | Hosted artifact rehearsal and validation should run on the PR. Owner release variable remains disabled. Live GHCR auth, tags and digests are checked after an authorized release. |
| 12 | One Compose, Arcane and independent cohosting | **BLOCKED** | Static Compose checks are independent of a live Arcane deployment. Verify cohosting and network behavior on staging. |
| 2 | Native Linux image and cross-runtime configuration sync | **NOT APPLICABLE** | Legacy's Linux manifest is empty. |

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

Copy `.env.example` to `.env` before the Compose command. The real-game suite allocates fresh storage, leaves all game ports unpublished, and uses temporary passwords. CI runs the image and fixture checks on pull requests. For the optional real-game run, a maintainer can check the opt-in line in a same-repository PR body or use the manual workflow's `full_game` input. For published images, repeat the [first-release smoke checks](../installation.md#first-release-smoke-checks) after owner-approved enablement.
