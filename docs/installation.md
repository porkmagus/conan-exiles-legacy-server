# Installation

Use Docker Engine and Compose v2 on a Linux `amd64` host. Allow about 25 GB of free disk and at least 8 GiB of RAM for a test server. The first boot downloads the pinned Windows Legacy depot from Steam and runs it under Wine. Allow about 2 GiB of network transfer and 4.15 GiB for the installed game. [Steam build and acquisition details](evidence/acquisition.md)

Follow the [quick start](../README.md#quick-start) with an empty `legacy-server-files` directory. The entrypoint assigns an empty root-owned directory to `PUID:PGID`. For a copied or pre-created directory, give that user write access while the container is stopped. Keep one server per data directory. [Migrate an existing Legacy installation](operations.md#migrate-an-existing-legacy-installation)

## Network and cohosting

| Traffic | Protocol | Legacy host default | Legacy container | Enhanced host default |
| --- | --- | --- | --- | --- |
| Game and direct connection | UDP | 7787 | 7787 | 7777 |
| Peer/ping | UDP | 7788 | 7788 | 7778 |
| Steam query | UDP | 27025 | 27025 | 27015 |
| RCON | TCP | localhost:25585 | 25575 | localhost:25575 |

For internet play, forward the three UDP host ports. Players direct-connect on the host game port. Test the in-game browser listing separately from A2S and direct connect. Keep RCON bound to `127.0.0.1`. [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/)

The default Legacy ports, project name and data directory are distinct from Enhanced's. To run a second Legacy instance, give its Compose copy a unique project name and `container_name`, change the host ports, and mount a separate data directory.

Conan tells Steam and joining clients its own game and query ports, so each UDP port must be the same on the host and in the container. To change one, edit both sides of its mapping and the matching `PORT` or `QUERY_PORT` under `environment` in Compose. The peer port is `PORT + 1`. To listen on a specific host IPv4 address, replace `0.0.0.0` on the UDP mappings. RCON is never advertised, so only its host-side number needs to change.

If an existing stack used `LEGACY_*` or `HOST_*` deployment overrides in `.env`, carry its image, names, bindings, ports, and storage path into the new Compose file before recreating it. Compare the result with `docker compose config` from the existing stack to keep the intended data mount.

## Arcane

Create a `conan-exiles-legacy` project on the Docker agent you want to use. Paste the repository's Compose file, add `.env` from `.env.example`, and deploy. Confirm the selected project directory and data mount on that agent. For another instance, make the same Compose edits described above.

Arcane pulls the image referenced in Compose when it deploys. If you use a custom build, push it to a registry the selected agent can pull from and put that image reference in Compose. [Arcane Projects](https://getarcane.app/docs/docker/projects)

## Images

`ghcr.io/porkmagus/conan-exiles-legacy-server:latest` and `:wine` point to the tested Wine image. Versioned tags include the build date, commit, and workflow run. Use a digest in the `image` field to pin an exact build. [Published package](https://github.com/porkmagus/conan-exiles-legacy-server/pkgs/container/conan-exiles-legacy-server)

Passing pushes to `main`, weekly builds on Sundays at 04:17 UTC, and manual runs on `main` promote the saved Wine image that passed validation. The weekly build refreshes the Ubuntu packages while keeping the Wine pin. Each promotion checks the main SHA before advancing its tags and records their digests in the workflow summary. Pull requests have read-only repository permissions and rehearse against a disposable registry.

For a local build, run `docker build --platform linux/amd64 -t hamcult-legacy:local .` from the repository checkout. Set `image` to `hamcult-legacy:local` in your test Compose file, then run `docker compose up -d`.

## Release smoke checks

1. Confirm the image's revision label and the Wine package pin. Start with a disposable bind mount and inspect `[UPDATE]` for the pinned manifest and `[READY]` for A2S.
2. Test a real Legacy client behind the intended network path. Verify direct connect, then query and browser listing from outside the host. Confirm a matching game build and that any join password works.
3. Check correct and incorrect RCON credentials. Join, make a disposable world change, stop, then verify the save confirmation and start again to verify persistence.
4. Exercise the listed Legacy Workshop examples on disposable data. Verify order, mount, backup and restore, and check both Compose and Arcane using their own project environment.
