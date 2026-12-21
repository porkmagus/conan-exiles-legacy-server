# Linux and Arcane validation

December 21, 2026. Test host `server2` ran Ubuntu 26.04.1 LTS amd64, Docker Engine 29.10.2 and Compose v5.8.1, with an Intel Core i5-4570T (4 logical CPUs) and about 15 GiB RAM. The test project used its own directory and LAN-only UDP port mappings, RCON on host loopback, a 2-CPU quota and 8 GiB memory cap. The Arcane 3.4.2 manager and edge agent deployed the candidate to this host.

## Registry and deployment

Built the candidate from `b2d001e`; the test image labelled that short revision. The loopback Registry 3 rehearsal pushed and pulled both `:latest` and `:wine` without rebuilding. Both resolved to `sha256:128174f33dfef67a84e16877ab68668263eff48a82ada486c8504eb77f6865da`, matching the original local image ID. GHCR was outside the rehearsal.

Created a disposable project using the repository Compose with an isolated top-level name, selected the server2 agent and populated its .env editor. Arcane attempted a registry pull on **Up** even with the initial test tag available locally. After selecting the loopback registry reference from the environment editor, Arcane deployed the candidate successfully. The same Arcane-created project rendered with Docker Compose v2-compatible syntax on the host. Separate host game, peer, query and localhost RCON mappings were verified. Arcane wrote its project environment file mode 0644, which was restricted to mode 0600 for this test.

The official standalone Docker Compose v2.39.4 asset also rendered that project and reported `conan-exiles-legacy running healthy`. Its published checksum was verified. The original Compose deployment and the Arcane project used a single file and a single persistent game mount.

## First boot and client

| UTC | Observation |
| --- | --- |
| 09:09:58 | Container started. The startup log recorded UID 1000/GID 1000 and began downloading app 443030, depot 443031, manifest 150091534874992432. |
| 09:11:08 | Pinned depot installed and validated, Wine game launched. |
| 09:12:49 | Real game answered A2S. First readiness from container startup was about 172 s. |
| 09:12:56 | Legacy RCON authenticated. A separate workstation A2S query hit the published LAN query port and returned the test server name and The Exiled Lands. |
| 09:13:22 | A separate, network-disabled bootstrap was stopped while DepotDownloader was active. It exited 0, retained its staging marker for retry and created no runnable game directory. |
| 09:15:50 | A real matching Legacy client joined through the published LAN game port. The operator confirmed gameplay and RCON showed one occupied player row. |
| 09:16:21 | The world stopped with container exit 0 and confirmed a world write. On the stopped copy, SQLite quick_check returned `ok` and the characters table contained one row. |
| 09:17:24 | After warm restart, the game reported one alive character and preserved the custom `Game.ini` key. Host-reported readiness was 68 s from restart initiation. |

A point-in-time sample early in the first run was 75.41% of one CPU, 3.37 GiB cgroup working memory, 2.15 GB received network traffic and 2.31 GB read / 5.96 GB written for cumulative block I/O. The point sample is not a steady-state average. An Internet listing check needs a separate reachable staging configuration. No player-world data from an existing deployment was used.

A 30-second sample of the live log reader recorded two 100-Hz CPU ticks, approximately 0.067% of one core, and 12,356 KiB RSS while 18,273 bytes were appended to the raw file. This is one observation of the candidate, without a paired disabled-reader trial.

An extra disconnected bootstrap using `no-new-privileges:true` and a reduced capability set ran the supervisor as UID 12345, assigned the empty volume to 12345:12346, and failed closed as configured because no depot was present and `UPDATE_ON_START=false`.

## Hosted checks

The [initial real-game CI run](https://github.com/porkmagus/conan-exiles-legacy-server/actions/runs/50765652940) reached A2S in 89 s from the test start, authenticated RCON, and confirmed a clean save during cleanup. Its test stopped early because `docker top` requires the PID column. The [next run](https://github.com/porkmagus/conan-exiles-legacy-server/actions/runs/50766824430) checked the non-root game process, accepted the correct RCON password, rejected a wrong one, and confirmed clean Wine saves on vanilla and warm starts. It exited before the mod scenario because the custom INI key assertion assumed Unix line endings. The harness now accepts the same key with Windows line endings.

[PR CI for runtime revision `1acb174`](https://github.com/porkmagus/conan-exiles-legacy-server/actions/runs/50767877935) succeeded. Its real-game suite passed vanilla, warm and two-mod Wine boots, recorded exit 0 on all three stops, preserved the custom INI key, and restored a real pre-mod archive into a disposable copy that passed SQLite `quick_check`. A2S first answered at 73 s, 126 s and 193 s from the beginning of the test harness, respectively. The two mods downloaded concurrently and mounted in the requested order. [Selected hosted output](hosted-real-game.txt)

Legacy occasionally returns a mismatched authentication packet ID. The watchdog retries only the CLI's specific pre-command authentication error and continues to treat other errors as an unknown server population. The upstream client has tracked this Conan interoperability issue. [gorcon CLI issue](https://github.com/gorcon/rcon-cli/issues/6)
