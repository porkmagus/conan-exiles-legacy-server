# Configuration

Copy `.env.example` to `.env` or use Arcane's project environment editor. Single-quote values containing `$` or `#`. Keep the file private. The shell rejects multiline, control-character and double-quoted values for game settings. Recreate the service after a Compose environment edit.

| Setting | Behavior |
| --- | --- |
| `PUID`, `PGID` | Defaults to 1000. Give the game user write access to the Legacy directory and its world files. |
| `UPDATE_ON_START` | `true` allows missing game files to be installed from the image's pinned depot. `false` requires a verified local game. Existing installs are verified on either setting. |
| `SERVER_NAME`, `MAX_PLAYERS` | Server name and advertised player limit. Defaults to `Conan Exiles Legacy Server` and 40. |
| `MAP` | Full Unreal map path. Defaults to `/Game/Maps/ConanSandbox/ConanSandbox` (The Exiled Lands). The depot also lists `/Game/DLC_EXT/DLC_Siptah/Maps/DLC_Isle_of_Siptah`. Confirm Siptah and custom maps on a disposable world before installing player data. |
| `SERVER_PASSWORD` | Join password in `Engine.ini`. Empty is public. |
| `ADMIN_PASSWORD` | An explicit nonempty value updates the admin password. Empty preserves the existing setting. |
| `RCON_PASSWORD` | Nonempty enables authentication and restart checks. Empty disables RCON and clears its configured password. |
| `MODS` | Ordered comma-separated Legacy Workshop IDs. Invalid entries fail startup. Duplicates keep the first occurrence. Empty removes the active list, and an existing world is backed up before removal. |
| `MOD_UPDATE_RESTART` | Defaults to `false`. Requires RCON. Checks periodically for a newer tagged mod and can broadcast before restarting. |
| `RESTART_WARNING_MINUTES` | Defaults to 5. Mod update broadcast countdown. |
| `RESTART_INTERVAL_HOURS` | Defaults to 0 (disabled). Starts counting after query readiness. Requires a positive empty RCON reply. |
| `HOST_GAME_PORT`, `HOST_PEER_PORT`, `HOST_QUERY_PORT`, `HOST_RCON_PORT` | Published ports for cohosting. RCON is published on host loopback. |
| `HOST_GAME_BIND`, `LEGACY_CONTAINER_NAME`, `LEGACY_DATA_DIR` | Optional host IPv4 bind address, container name and persistent path overrides for a separate test or cohosted instance. |

Inside the container the default game, peer, query and RCON ports are 7777, 7778, 27015 and 25575. For custom Compose target ports use `PORT`, `QUERY_PORT` and `RCON_PORT` in the service environment and keep the peer target equal to `PORT + 1`. Prefer keeping the two adjacent host game ports together.

## Configuration files

Operator files are under `legacy-server-files/game/ConanSandbox/Saved/Config/WindowsServer`. The wrapper edits individual owned INI keys and preserves unrelated sections. Legacy expects WindowsServer configuration. Copy settings from a confirmed Legacy installation only and review its map and server rules before starting. The game can write defaults of its own.

## Workshop

Sample set `MODS=880454836,3695456926` uses [Pippi Legacy](https://steamcommunity.com/sharedfiles/filedetails/?id=880454836) and [Exiles Fishing Legacy](https://steamcommunity.com/sharedfiles/filedetails/?id=3695456926). Both mounted and registered controllers on the pinned Windows game in the [runtime probe](evidence/runtime.md). The download API uses app `440900`. The wrapper requires an exclusive `Legacy` Workshop tag for a new download and rejects explicit Enhanced content. Tags describe publisher metadata. Verify each item in a disposable world using the matching Legacy client.

The wrapper verifies one PAK per item, replaces the active list only after all requested items are verified, and preserves its order. If Steam cannot deliver a newer version, a previously verified installed PAK can stay active. If required content is missing or damaged and cannot be downloaded, the world stays stopped. Changing or clearing the list can change the world even when the game itself has the same build. Back up and test intentional removals.
