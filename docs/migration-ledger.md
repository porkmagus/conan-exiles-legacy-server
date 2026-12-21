# Enhanced to Legacy migration ledger

## Baseline

Fetched both default branches on December 21, 2026. Both use `main`. GitHub reported zero open pull requests in each.

| Repository | Default commit | Git tree | Observed checkout |
| --- | --- | --- | --- |
| Enhanced, reference | `755f6167cdf96e06de603cb2494c84c8bc3ff972` | `abf25fcd39fb20327a2f465c23456863458cf491` | Sibling checkout on the same commit with untracked `AGENT-PROMPT.md`, a log and `reference/`. Used fetched tracked objects. |
| Legacy, target | `04302317959b859f91a906e0514a4c7c299ba103` | `36b8d5b97039c276f8b7f86c74a0a4c07d6da66b` | Clean before branching to `migration/enhanced-infrastructure-parity`. |

The two hashes provided in the assignment resolve to commits. Neither fetched tree contains an `AGENTS.md`, and no workspace-root or parent instructions file was present. Enhanced’s recent merges are #27 (group warning wording), #26 (log intelligence) and #25 (stability and performance audit). Legacy’s recent changes added bidirectional Linux and Windows INI copies, added Wine, restored mod update restarts and set the Steam app ID for browser listing. Enhanced uses one Compose file plus `.env.example`. The reference CI makes Wine `:latest` and `:wine` and native `:native`.

## Subsystems

The implementation rows reference the candidate. The [acceptance matrix](evidence/verification.md) tracks outstanding release gates.

| Enhanced path and behavior | Legacy baseline | Decision and rationale | Implementation | Evidence and status |
| --- | --- | --- | --- | --- |
| `scripts/functions.sh`, public Steam app by OS | Same app without a branch | Adapt. The public branch serves Enhanced. Pin the UE4 depot and manifest. | `scripts/install.sh`, `scripts/legacy-depot.sha256` | Anonymous clean install PASS. [Acquisition](evidence/acquisition.md) |
| `Dockerfile`, native Linux | Advertised by default | Not applicable. Legacy Linux manifest is empty. | `Dockerfile`, Wine only | Steam metadata |
| `Dockerfile`, Ubuntu, WineHQ WoW64, signed repository, hashed tools, weekly refresh | Debian, i386, separate .NET, unchecked downloads | Adapt Wine-only and verify on Legacy | `Dockerfile`, `scripts/init.sh`, `scripts/start.sh`, `scripts/healthcheck.sh`, Compose | Implemented; see candidate checks in [matrix](evidence/verification.md). |
| `.dockerignore`, `.gitattributes`, `.gitignore`, root-owned scripts | No Docker allowlist, shell LF, single mount ignore, scripts in player home | Adapt | `Dockerfile`, `scripts/init.sh`, `scripts/start.sh`, `scripts/healthcheck.sh`, Compose | Implemented; see candidate checks in [matrix](evidence/verification.md). |
| `scripts/init.sh`, identity and ownership | Allows UID/GID collision, repeated recursive ownership changes | Adapt. Check identity and stale/mixed volumes first. | `Dockerfile`, `scripts/init.sh`, `scripts/start.sh`, `scripts/healthcheck.sh`, Compose | Implemented; see candidate checks in [matrix](evidence/verification.md). |
| Compose, `.env.example`, Arcane | Enhanced upstream image and name, public RCON | Adapt. Legacy storage, names, localhost RCON and independent host ports. | `Dockerfile`, `scripts/init.sh`, `scripts/start.sh`, `scripts/healthcheck.sh`, Compose | Implemented; see candidate checks in [matrix](evidence/verification.md). |
| `scripts/start.sh`, settings and maps | Rewrites Game.ini, unchecked inputs, unconditional cross-runtime copies | Adapt owned-key edits and validate before touching data. Cross-runtime copying is inapplicable. | `Dockerfile`, `scripts/init.sh`, `scripts/start.sh`, `scripts/healthcheck.sh`, Compose | Implemented; see candidate checks in [matrix](evidence/verification.md). |
| `scripts/healthcheck.sh`, launch and A2S | Process-only health | Adapt against real UE4 replies | `Dockerfile`, `scripts/init.sh`, `scripts/start.sh`, `scripts/healthcheck.sh`, Compose | Implemented; see candidate checks in [matrix](evidence/verification.md). |
| `scripts/start.sh`, interrupted updates and backup marker | In-place update always appears successful | Adapt. Preserve verified files and separate staging. | `scripts/install.sh`, `scripts/world.py`, `scripts/mods.py`, `scripts/supervise.py`, `scripts/watchdog.py` | Implemented; scope of fixture and real evidence in [matrix](evidence/verification.md). |
| `scripts/start.sh`, SQLite checks, space, archives and retention | No automatic pre-change archive | Adapt for Legacy DBs and stopped saves | `scripts/install.sh`, `scripts/world.py`, `scripts/mods.py`, `scripts/supervise.py`, `scripts/watchdog.py` | Implemented; scope of fixture and real evidence in [matrix](evidence/verification.md). |
| `scripts/functions.sh` and `scripts/start.sh`, Workshop order, detection, staging and fallback | Serial fetch, timestamps only, ambiguous PAK search | Adapt after UE4 compatibility and loader tests | `scripts/install.sh`, `scripts/world.py`, `scripts/mods.py`, `scripts/supervise.py`, `scripts/watchdog.py` | Implemented; scope of fixture and real evidence in [matrix](evidence/verification.md). |
| `scripts/init.sh`, `start.sh` and `functions.sh`, PID1, stop, backoff | Process search and TERM, no confirmed save | Adapt supervision and use observed stop evidence | `scripts/install.sh`, `scripts/world.py`, `scripts/mods.py`, `scripts/supervise.py`, `scripts/watchdog.py` | Implemented; scope of fixture and real evidence in [matrix](evidence/verification.md). |
| `scripts/watchdog.sh`, RCON and scheduled/mod restarts | Error-like RCON replies may count as empty | Adapt positive emptiness and update detection | `scripts/install.sh`, `scripts/world.py`, `scripts/mods.py`, `scripts/supervise.py`, `scripts/watchdog.py` | Implemented; scope of fixture and real evidence in [matrix](evidence/verification.md). |
| Branding, `assets/readme/*` and `scripts/hamcult.png` | Upstream marketing and branding | Port HamCult assets and generators, title and revision identify Legacy | `assets/readme/*`, `scripts/branding`, `README.md` | HamCult assets copied from the pinned reference. |
| `scripts/gamelog.py`, latest grouping, attribution, filtering and fail-open | Raw output | Adapt under observed UE4 grammar | `scripts/gamelog.py`, `bench/*`, [runtime evidence](evidence/runtime.md) | Real excerpts and paced replay; paired Wine benchmarks open. |
| `.github/scripts/*`, smoke, lifecycle, log replay tests | None | Adapt tests using synthetic faults and real Legacy log excerpts | `.github/scripts/*` | State and log PASS locally; hosted image validation and optional game test pending. |
| `bench/*`, measurements and alternating pairs | None | Adapt methodology and verify mods; record Legacy measurements separately | `scripts/gamelog.py`, `bench/*`, [runtime evidence](evidence/runtime.md) | Real excerpts and paced replay; paired Wine benchmarks open. |
| `.github/workflows/ci.yml`, build/rehearse/publish tested images | Developer/release workflows target Docker Hub | Adapt Wine-only, keep publication gated for owner | `.github/workflows/ci.yml`, operator documents | Implemented; owner-controlled publication remains off. |
| `README.md`, `docs/{installation,configuration,operations,troubleshooting}.md`, `docs/templates/*`, `SECURITY.md` | README with upstream links | Adapt for first install, cohosting, restore, migration, security and banner | `.github/workflows/ci.yml`, operator documents | Implemented; owner-controlled publication remains off. |
| `docs/evidence/*`, audit, refinements, roadmap and raw captures | None | Use for test design. Legacy needs its own captures, benchmarks, matrix and limitations. | This ledger and [acquisition](evidence/acquisition.md) | In progress |
| `LICENSE`, GPL version 3 | Same text | Preserve original history and license | `LICENSE` | Files compare equal |
