# Operations

## Update the image

With `:latest` or `:wine` in the Compose file, run `docker compose pull` followed by `docker compose up -d`. Keep the existing data mount when recreating the container. The image controls the pinned Steam depot. [Published tags and rollback digests](installation.md#images)

## Stop and health

Use `docker compose stop` before copying or restoring world files. Docker allows 180 seconds. The candidate gives the Wine game up to 150 seconds after its console interrupt and treats the save as unconfirmed unless the process exits successfully, logs the observed UE4 closing sequence, and a changed world file passes SQLite checks. A shutdown without a new world write can report unconfirmed. Check the exit code and raw log before using a stopped world as a recovery copy.

`[READY]` means the running server answered A2S on its query port. Read failures or subsequent crashes make the health probe fail. Docker health does not measure client reachability. The wrapper delays repeated failures from 60 seconds up to 16 minutes. A scheduled or Workshop restart exits the container and relies on `restart: unless-stopped`. Scheduled restart requires uptime and the exact Legacy empty-player header. Workshop restarts can broadcast and suppress repeat restarts for an update that failed to download.

## Back up and restore

Stop the container and copy the whole `legacy-server-files` tree to a separate storage location. The automatic pre-change archive runs when the managed map or mod list changes and a world exists. It checks active SQLite world files, requires disk headroom, includes database WALs where present, copies INIs and the old modlist, writes an atomic archive in `backups/`, and keeps three. A failed archive keeps the server stopped. Logs and PAKs are outside the automatic archive.

To restore, leave the original data stopped and intact. In a new disposable Legacy deployment, independently install the same pinned game and stop the container. Review the archive with `tar -tzf`, and extract it into a separate directory. Copy active databases and their matching WALs, reviewed Windows config and the exact compatible mod set into the new install. Reuse neither stale database journal files nor Enhanced saves. Run `PRAGMA quick_check(1)` on the extracted database and confirm the same map, mod versions and saved progress in game before switching the production directory. The backup does not contain the game or mod binaries. An earlier image digest alone cannot restore a changed game or mod.

## Migrate an existing Legacy installation

1. Record the existing server edition and executable version, map, ports, mod IDs and versions, and credentials needed to test. Stop the old container and make a full offline copy, including the image reference, Compose, `.env`, mods and world.
2. Deploy the new candidate with entirely separate storage and unused ports. Install the pinned depot and stop. Confirm source databases are from Legacy. Files previously downloaded using an unqualified `443030` command need positive identification. Keep the old installation, especially any Enhanced data, intact.
3. Test a copy of the verified Legacy save in the candidate. Copy only the necessary world files, matching journals and reviewed `WindowsServer` INIs to `game/ConanSandbox/Saved`. Review mod versions and add the ordered set to `.env`. Ensure `PUID:PGID` can write the copy. Keep the source engine binaries outside the new volume.
4. Verify direct join, persistence after shutdown, observed map, mod registration and operator access. Use your normal approval process to cut over. If validation fails, stop the candidate, retain its logs and run the original image with the original untouched directory.

A future pinned game build change requires an explicit offline validation and migration plan. The current image refuses to reinterpret older or foreign server builds.

## Logs and hardening

`docker compose logs -f` shows the HamCult banner, revision, lifecycle phases and game output. Raw UE4 logs remain in `game/ConanSandbox/Saved/Logs`. Bounded `[GAME]` messages summarize recent warnings and errors. A named mod asset is a lead, and the log may give no known owner. Raw logs can contain network identifiers, player names, admin commands and game settings. Redact them before sharing.

The game runs as the configured non-root user. The standard deployment needs neither privileged mode nor host networking. Use a dedicated bind mount, limit access to it, and set Docker log retention as appropriate. The application disables privilege gains at runtime. Validate additional capability restrictions or a read-only root filesystem on a staging host before adopting them.

An optional bootstrap restriction is Docker's `no-new-privileges:true` with all capabilities dropped except `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `SETUID`, and `SETGID` for the entrypoint. A disposable test verified alternate UID/GID assignment, first-mount ownership, and the expected refusal to launch an empty volume with first acquisition disabled. The full-game runs used the default capability set.
