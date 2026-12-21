<p align="center">
  <a href="https://hamcult.com"><img src="assets/readme/hero.webp" alt="HamCult pig wizard stirring a glowing cauldron" width="1000"></a>
</p>

<h1 align="center">Conan Exiles Legacy Dedicated Server</h1>

<p align="center">Host a Conan Exiles Legacy server in Docker with Wine, Steam Workshop mods, and automatic restarts.</p>

<p align="center">
  <strong><a href="#quick-start">Quick start</a></strong> ·
  <a href="#arcane">Arcane</a> ·
  <a href="#server-images">Server images</a> ·
  <a href="docs/configuration.md">Configuration</a> ·
  <a href="#documentation">Docs</a> ·
  <a href="https://github.com/porkmagus/conan-exiles-legacy-server/pkgs/container/conan-exiles-legacy-server">Package</a>
</p>

<p align="center"><img src="assets/readme/divider.svg" alt="" width="900"></p>

## Quick start

Use a Linux `amd64` host with Docker Engine, Compose v2, about 25 GB of free disk, and at least 8 GiB of RAM.

**1. Get the two files.** Keep [`docker-compose.yml`](docker-compose.yml) and [`.env.example`](.env.example) together and copy the example to `.env`.

```sh
mkdir -p conan-exiles-legacy && cd conan-exiles-legacy
curl -fsSLO https://raw.githubusercontent.com/porkmagus/conan-exiles-legacy-server/main/docker-compose.yml
curl -fsSLO https://raw.githubusercontent.com/porkmagus/conan-exiles-legacy-server/main/.env.example
test -e .env || (umask 077; cp .env.example .env)
```

**2. Edit `.env`.** Set the server name and any passwords you want to use. `SERVER_PASSWORD` is the join password. `RCON_PASSWORD` enables RCON and automatic restart checks. Keep single quotes around values containing `$` or `#`.

**3. Start the server.**

```sh
docker compose up -d
docker compose logs -f
```

The first boot downloads about 2 GiB from Steam. Leave `UPDATE_ON_START=true` for that boot. Once the log shows `[READY]`, select **Conan Exiles Legacy** in Steam under **Properties → Game Versions & Betas** and direct-connect to your server on UDP port `7787`.

For internet play, forward UDP ports `7787`, `7788`, and `27025` to the host. [Ports and cohosting](docs/installation.md#network-and-cohosting)

## Arcane

1. Create a project named `conan-exiles-legacy` and paste in the Compose file below.
2. Add the project’s `.env` file using [`.env.example`](.env.example) and set your game settings.
3. Deploy and follow the log. [Arcane setup](docs/installation.md#arcane)

<details>
<summary><strong>Show docker-compose.yml to copy</strong></summary>

```yaml
# HamCult Conan Exiles Legacy. Copy .env.example to .env and run docker compose up -d.
name: conan-exiles-legacy
services:
  conan-exiles-legacy:
    image: ghcr.io/porkmagus/conan-exiles-legacy-server:latest
    platform: linux/amd64
    restart: unless-stopped
    container_name: conan-exiles-legacy
    stop_grace_period: 180s
    ports:
      # Conan advertises its own ports to Steam and clients, so each UDP port must match on both sides.
      - 0.0.0.0:7787:7787/udp
      - 0.0.0.0:7788:7788/udp
      - 0.0.0.0:27025:27025/udp
      # RCON is available from the host only.
      - 127.0.0.1:25585:25575/tcp
    env_file:
      - .env
    environment:
      PORT: 7787
      QUERY_PORT: 27025
    volumes:
      - ./legacy-server-files:/home/steam/server-files
```

</details>

## Server images

The `:latest` and `:wine` tags point to the same tested image. It runs the pinned Windows Legacy server under Wine on Linux `amd64`. Set `image` in Compose to a versioned tag or digest to pin a release. [Image and build details](docs/installation.md#images)

## Configuration

- **Workshop mods** go in `MODS` as comma-separated Legacy Workshop IDs in load order.
- **Mod update restarts** use `MOD_UPDATE_RESTART=true`. **Scheduled restarts** use `RESTART_INTERVAL_HOURS` and wait for an empty server. Both require `RCON_PASSWORD`.
- **Game files, saves, settings, and mods** live in `./legacy-server-files`. Stop the server before backing up or editing its files.

After editing `.env`, run `docker compose up -d` again or redeploy in Arcane. Edit the Compose file to change host ports, the image, or the storage path. [All settings](docs/configuration.md)

## Documentation

| Page | Covers |
| --- | --- |
| [Installation](docs/installation.md) | Ports, Arcane, cohosting, and images |
| [Configuration](docs/configuration.md) | Game settings, INI files, and Workshop |
| [Operations](docs/operations.md) | Updates, shutdown, backups, restore, and migration |
| [Troubleshooting](docs/troubleshooting.md) | Joining, RCON, downloads, and permissions |
| [Verification](docs/evidence/verification.md) | Test results and open deployment checks |
| [Security](SECURITY.md) | Private vulnerability reporting |

The [migration ledger](docs/migration-ledger.md) records the work adapted from [HamCult’s Enhanced server](https://github.com/porkmagus/conan-exiles-enhanced-server).

<p align="center"><img src="assets/readme/divider.svg" alt="" width="900"></p>

## License and credits

This project retains the Git history and [GPLv3 license](LICENSE) of the server container work by [indifferentbroccoli](https://github.com/indifferentbroccoli/conan-exiles-enhanced-server-docker). The game is distributed by Funcom through Steam.
