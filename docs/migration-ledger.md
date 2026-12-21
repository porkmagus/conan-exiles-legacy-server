# Enhanced to Legacy migration ledger

## Baseline

Fetched both default branches on December 21, 2026. Both use `main`. GitHub reported zero open pull requests in each.

| Repository | Default commit | Git tree | Observed checkout |
| --- | --- | --- | --- |
| Enhanced, reference | `755f6167cdf96e06de603cb2494c84c8bc3ff972` | `abf25fcd39fb20327a2f465c23456863458cf491` | Sibling checkout on the same commit with untracked `AGENT-PROMPT.md`, a log and `reference/`. Used fetched tracked objects. |
| Legacy, target | `04302317959b859f91a906e0514a4c7c299ba103` | `36b8d5b97039c276f8b7f86c74a0a4c07d6da66b` | Clean before branching to `migration/enhanced-infrastructure-parity`. |

The two hashes provided in the assignment resolve to commits. Neither fetched tree contains an `AGENTS.md`, and no workspace-root or parent instructions file was present. Enhanced’s recent merges are #27 (group warning wording), #26 (log intelligence) and #25 (stability and performance audit). Legacy’s recent changes added bidirectional Linux and Windows INI copies, added Wine, restored mod update restarts and set the Steam app ID for browser listing. Enhanced uses one Compose file plus `.env.example`. The reference CI makes Wine `:latest` and `:wine` and native `:native`.

## Subsystems

| Enhanced path and behavior | Legacy baseline | Decision and rationale | Implementation | Evidence and status |
| --- | --- | --- | --- | --- |
| `scripts/functions.sh`, public Steam app by OS | Same app without a branch | Adapt. The public branch serves Enhanced. Pin the UE4 depot and manifest. | Acquisition evidence; runtime gate planned | Anonymous clean install PASS. [Acquisition](evidence/acquisition.md) |
| `Dockerfile`, native Linux | Advertised by default | Not applicable. Legacy Linux manifest is empty. | Wine-only candidate planned | Steam metadata |
| `Dockerfile`, Ubuntu, WineHQ WoW64, signed repository, hashed tools, weekly refresh | Debian, i386, separate .NET, unchecked downloads | Adapt Wine-only and verify on Legacy | Candidate planned | M1 pending |
| `.dockerignore`, `.gitattributes`, `.gitignore`, root-owned scripts | No Docker allowlist, shell LF, single mount ignore, scripts in player home | Adapt | Candidate planned | M1 pending |
| `scripts/init.sh`, identity and ownership | Allows UID/GID collision, repeated recursive ownership changes | Adapt. Check identity and stale/mixed volumes first. | Candidate planned | M1 pending |
| Compose, `.env.example`, Arcane | Enhanced upstream image and name, public RCON | Adapt. Legacy storage, names, localhost RCON and independent host ports. | Candidate planned | M1 pending |
| `scripts/start.sh`, settings and maps | Rewrites Game.ini, unchecked inputs, unconditional cross-runtime copies | Adapt owned-key edits and validate before touching data. Cross-runtime copying is inapplicable. | Candidate planned | M1 pending |
| `scripts/healthcheck.sh`, launch and A2S | Process-only health | Adapt against real UE4 replies | Candidate planned | M1 pending |
| `scripts/start.sh`, interrupted updates and backup marker | In-place update always appears successful | Adapt. Preserve verified files and separate staging. | Candidate planned | M2 pending |
| `scripts/start.sh`, SQLite checks, space, archives and retention | No automatic pre-change archive | Adapt for Legacy DBs and stopped saves | Candidate planned | M2 pending |
| `scripts/functions.sh` and `scripts/start.sh`, Workshop order, detection, staging and fallback | Serial fetch, timestamps only, ambiguous PAK search | Adapt after UE4 compatibility and loader tests | Candidate planned | M2 pending |
| `scripts/init.sh`, `start.sh` and `functions.sh`, PID1, stop, backoff | Process search and TERM, no confirmed save | Adapt supervision and use observed stop evidence | Candidate planned | M2 pending |
| `scripts/watchdog.sh`, RCON and scheduled/mod restarts | Error-like RCON replies may count as empty | Adapt positive emptiness and update detection | Candidate planned | M2 pending |
| Branding, `assets/readme/*` and `scripts/hamcult.png` | Upstream marketing and branding | Port HamCult assets and generators, title and revision identify Legacy | Candidate planned | M1/M4 pending |
| `scripts/gamelog.py`, latest grouping, attribution, filtering and fail-open | Raw output | Adapt under observed UE4 grammar | Candidate planned | M3 pending |
| `.github/scripts/*`, smoke, lifecycle, log replay tests | None | Adapt tests using synthetic faults and real Legacy log excerpts | Candidate planned | M2–M4 pending |
| `bench/*`, measurements and alternating pairs | None | Adapt methodology and verify mods; record Legacy measurements separately | Candidate planned | M3 pending |
| `.github/workflows/ci.yml`, build/rehearse/publish tested images | Developer/release workflows target Docker Hub | Adapt Wine-only, keep publication gated for owner | Candidate planned | M4 pending |
| `README.md`, `docs/{installation,configuration,operations,troubleshooting}.md`, `docs/templates/*`, `SECURITY.md` | README with upstream links | Adapt for first install, cohosting, restore, migration, security and banner | Candidate planned | M4 pending |
| `docs/evidence/*`, audit, refinements, roadmap and raw captures | None | Use for test design. Legacy needs its own captures, benchmarks, matrix and limitations. | This ledger and [acquisition](evidence/acquisition.md) | In progress |
| `LICENSE`, GPL version 3 | Same text | Preserve original history and license | `LICENSE` | Files compare equal |
