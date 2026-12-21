# Enhanced to Legacy migration ledger

## Baseline

Fetched both default branches on December 21, 2026. Both use `main`. GitHub reported zero open pull requests in each at baseline.

| Repository | Default commit | Git tree | Observed checkout |
| --- | --- | --- | --- |
| Enhanced, reference | `755f6167cdf96e06de603cb2494c84c8bc3ff972` | `abf25fcd39fb20327a2f465c23456863458cf491` | Sibling checkout on the same commit with untracked `AGENT-PROMPT.md`, a log and `reference/`. Used fetched tracked objects. |
| Legacy, target | `04302317959b859f91a906e0514a4c7c299ba103` | `36b8d5b97039c276f8b7f86c74a0a4c07d6da66b` | Clean before branching to `migration/enhanced-infrastructure-parity`. |

The two identifiers provided in the assignment resolve to commits. Neither fetched tree contains an `AGENTS.md`, and no workspace-root or parent instructions file was present. Enhanced’s recent merges are #27 (group warning wording), #26 (log intelligence) and #25 (stability and performance audit). Legacy’s recent changes added bidirectional Linux and Windows INI copies, added Wine, restored mod update restarts and set the Steam app ID for browser listing. Enhanced uses one Compose file plus `.env.example`. Its reference CI makes Wine `:latest` and `:wine` and native `:native`.

## Subsystems

The [acceptance matrix](evidence/verification.md) distinguishes fixture checks from real-game and release gates.

| Enhanced path and behavior | Legacy baseline | Decision and rationale | Implementation | Evidence and status |
| --- | --- | --- | --- | --- |
| `scripts/functions.sh`, default Steam app by OS | Same app without a branch | Adapt. Pin the UE4 Windows depot and verify its identity before running. | `scripts/install.sh`, `scripts/verify_depot.py`, `scripts/legacy-depot.{sha256,files}` | Clean acquisition, identity and reused-depot checks passed. [Acquisition](evidence/acquisition.md) |
| `Dockerfile`, native Linux | Advertised by default | Not applicable. Legacy Linux manifest has zero bytes. | `Dockerfile`, Wine-only image | [Steam metadata](evidence/acquisition.md) |
| `Dockerfile`, Ubuntu, WineHQ WoW64, verified repository and tools, weekly refresh | Debian, i386, separate .NET, unchecked downloads | Adapt to the verified WineHQ build and update schedule. | `Dockerfile`, `.github/workflows/ci.yml` | Built and booted a real Legacy game. [Linux](evidence/linux.md) |
| `.dockerignore`, `.gitattributes`, `.gitignore`, root-owned scripts | No Docker allowlist, shell LF, scripts in the game user's home | Port source isolation. | `.dockerignore`, `.gitattributes`, `.gitignore`, `Dockerfile` | Root-owned script and build checks passed in CI. |
| `scripts/init.sh`, identity and ownership | Allows UID/GID collisions and repeats recursive ownership changes | Adapt to reject collisions and lock a writable volume without changing ownership of existing data. | `scripts/init.sh`, `scripts/supervise.py` | Non-root live game and alternate identity bootstrap. [Linux](evidence/linux.md) |
| Compose, `.env.example`, Arcane | Enhanced upstream image and name, public RCON | Adapt names, storage, ports and Arcane pull behavior. | `docker-compose.yml`, `.env.example`, `README.md` | Compose v2, Arcane deployment, LAN query passed. [Linux](evidence/linux.md) |
| `scripts/start.sh`, settings and maps | Rewrites Game.ini, unchecked inputs, cross-runtime copies | Adapt INI key updates and validate input. WindowsServer is the sole config runtime. | `scripts/start.sh`, `scripts/functions.sh`, `scripts/mods.py` | Custom key persisted after warm Wine restart. [Linux](evidence/linux.md) |
| `scripts/healthcheck.sh`, launch and A2S | Process-only health | Port the real query check. | `scripts/healthcheck.sh`, `scripts/supervise.py` | Real in-container, LAN A2S and matching client proof. [Linux](evidence/linux.md) |
| `scripts/start.sh`, interrupted updates and backup marker | In-place update always appears successful | Adapt to edition-pinned, resumable staged install. Future builds require explicit migration of verified data. | `scripts/install.sh`, `scripts/verify_depot.py` | Clean installs and stop during a download attempt on a disposable volume. |
| `scripts/start.sh`, SQLite checks, space, archives and retention | No automatic pre-change archive | Adapt to quiescent Legacy SQLite, WALs and Windows configuration. | `scripts/world.py`, `scripts/mods.py` | Fault checks and restore fixtures passed. A real played server save passed SQLite validation. |
| `scripts/functions.sh` and `scripts/start.sh`, Workshop order, metadata and atomic changes | Serial fetch, timestamps only, ambiguous PAK search | Adapt to publisher-tagged Legacy content and one verified PAK per item. | `scripts/mods.py` | Two real items mounted in order on Windows, including nested paths. Fixture updates, corrupt downloads, fallbacks and removal passed. |
| `scripts/init.sh`, `start.sh`, and `functions.sh`, PID1, stop and backoff | Process search and TERM, no confirmed save | Adapt to the observed UE4 exit, post-stop DB write, process group and Wine prefix cleanup. | `scripts/init.sh`, `scripts/supervise.py` | Real Wine save, clean stop and persisted character. [Linux](evidence/linux.md) |
| `scripts/watchdog.sh`, RCON and restart triggers | Error-like replies may count as empty | Adapt to Legacy's exact empty header, auth-mismatch retry and failed update suppression. | `scripts/watchdog.py` | Real authenticated empty and occupied replies. Mock clock checks restart timing, broadcasts and error handling. |
| `assets/readme/*`, `scripts/branding`, `scripts/hamcult.png`, banner guide | Upstream marketing and branding | Port HamCult mark and generators, show the Legacy runtime and revision. | `assets/readme/*`, `scripts/branding`, `scripts/hamcult.png`, `scripts/functions.sh`, `docs/templates/startup-banner.md` | Assets from pinned reference, startup inspected on Linux. |
| `scripts/gamelog.py`, warning wording, bounded grouping, attribution and fail-open | Raw output | Adapt to UE4 prefixes, mount lines and controller registration. | `scripts/gamelog.py`, `scripts/supervise.py` | Real Windows fixture, paced replay, separate synthetic fatal and malformed cases. [Runtime](evidence/runtime.md) |
| `.github/scripts/*`, smoke, lifecycle and log tests | None | Adapt to real Legacy observations with independent fixture and live jobs. | `.github/scripts/*` | ShellCheck, Compose, fixtures, image smoke and hosted registry rehearsal passed. |
| `bench/*`, alternating trials, cgroups and log load | None | Adapt measurement methods and use independent Legacy builds and saves. | `bench/pairs.sh`, `bench/run.sh`, `bench/replay.py`, `bench/windows-probe.py` | Windows replay and Linux measurements are recorded. [Runtime](evidence/runtime.md) · [Linux](evidence/linux.md) |
| `.github/workflows/ci.yml`, one tested-image pipeline and publication | Developer and release workflows target Docker Hub | Adapt promotion without rebuilding and guard main publication. | `.github/workflows/ci.yml` | Local registry rehearsal passed on Actions and server2. Owner-controlled GHCR remains off. |
| `README.md`, `docs/{installation,configuration,operations,troubleshooting}.md`, `docs/templates/*`, `SECURITY.md` | Older README with upstream links | Adapt the operator contract, troubleshooting, migration, backup and Arcane notes. | `README.md`, `docs/*`, `SECURITY.md` | Quick start mirrors Compose; restore and first-release checks documented. |
| `docs/evidence/*`, audit, roadmap, benchmarks and raw captures | None | Reuse test design while gathering Legacy evidence. | This ledger, `docs/evidence/*` and the redacted fixture | Legacy outcomes tracked in the [matrix](evidence/verification.md). |
| `LICENSE`, GPL version 3 | Same text | Preserve history and attribution. | `LICENSE`, README credits | License files compare equal. |
