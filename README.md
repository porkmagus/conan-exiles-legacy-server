<p align="center"><a href="https://hamcult.com"><img src="assets/readme/hero.webp" alt="HamCult" width="1000"></a></p>

<h1 align="center">Conan Exiles Legacy Dedicated Server</h1>

<p align="center">Host the Unreal Engine 4 Legacy edition on Linux amd64 with Docker and Wine.</p>

<p align="center"><a href="#quick-start">Quick start</a> · <a href="#arcane">Arcane</a> · <a href="docs/configuration.md">Configuration</a> · <a href="docs/operations.md">Operations</a> · <a href="docs/evidence/verification.md">Verification</a> · <a href="https://github.com/porkmagus/conan-exiles-enhanced-server">Enhanced sister project</a></p>

<p align="center"><img src="assets/readme/divider.svg" alt="" width="900"></p>

## Quick start

**Release candidate.** Use a local image and disposable data while the release gates in [Verification](docs/evidence/verification.md) are open. The planned GHCR tags `:latest` and `:wine` will both select the Wine image. Legacy’s Steam branch has only a Windows game server.

Use a Linux amd64 host with Docker Engine and Compose v2. Allow about 2 GiB network transfer for the pinned game, 4.15 GiB for its installed files, and additional room for Wine, mods, staging and backups. Start testing with at least 8 GiB RAM and 25 GB free disk, and measure with your chosen player count and mods.

Clone this repository, copy [`.env.example`](.env.example) to `.env`, and review its settings. Build and start the candidate from the checked-out source.

```sh
test -e .env || (umask 077; cp .env.example .env)
docker build --platform linux/amd64 -t hamcult-legacy:local .
LEGACY_IMAGE=hamcult-legacy:local docker compose up -d
docker compose logs -f
```

After an owner-approved GHCR release, the same Compose file can use its default image by running `docker compose up -d` with no `LEGACY_IMAGE` override.

```yaml
# HamCult Conan Exiles Legacy. Copy .env.example to .env, then run docker compose up -d.
name: conan-exiles-legacy
services:
  conan-exiles-legacy:
    image: ${LEGACY_IMAGE:-ghcr.io/porkmagus/conan-exiles-legacy-server:latest}
    platform: linux/amd64
    restart: unless-stopped
    container_name: ${LEGACY_CONTAINER_NAME:-conan-exiles-legacy}
    stop_grace_period: 180s
    ports:
      - "${HOST_GAME_BIND:-0.0.0.0}:${HOST_GAME_PORT:-7787}:7777/udp"
      - "${HOST_GAME_BIND:-0.0.0.0}:${HOST_PEER_PORT:-7788}:7778/udp"
      - "${HOST_GAME_BIND:-0.0.0.0}:${HOST_QUERY_PORT:-27025}:27015/udp"
      - "127.0.0.1:${HOST_RCON_PORT:-25585}:25575/tcp"
    env_file:
      - .env
    volumes:
      - "${LEGACY_DATA_DIR:-./legacy-server-files}:/home/steam/server-files"
```

Wait for the `[READY]` line. In Steam, select **Conan Exiles Legacy** in the client's **Properties → Game Versions & Betas**. Direct-connect to the server's host and published game port, `7787/udp` by default. For internet play, forward `7787/udp`, `7788/udp` and `27025/udp`. Keep RCON at `127.0.0.1:25585/tcp`. Browser listing and access from another network require separate checks.

## Arcane

Create a Compose project with the checked-in Compose file, name it `conan-exiles-legacy`, and put the example values in the project’s environment editor. Save them as the project’s `.env` so Compose can use both variable interpolation and `env_file`. If you test a local build, point `LEGACY_IMAGE` to a registry the target agent can pull from. For a separate temporary project, give the pasted Compose its own top-level `name` and set a unique `LEGACY_CONTAINER_NAME`, storage directory and host port set in that project's environment. Confirm the intended mount before starting. [Arcane Projects](https://getarcane.app/docs/docker/projects) · [Installation](docs/installation.md)

## Documentation

- [Installation and cohosting](docs/installation.md)
- [Environment, INI files and Workshop](docs/configuration.md)
- [Stopping, backups, restore and migration](docs/operations.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security policy](SECURITY.md)
- [Migration ledger](docs/migration-ledger.md) and [verification matrix](docs/evidence/verification.md)

This project retains the original Git history and [GPLv3 license](LICENSE), including the server container work from [indifferentbroccoli](https://github.com/indifferentbroccoli/conan-exiles-enhanced-server-docker). The game is distributed by Funcom through Steam.
