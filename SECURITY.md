# Security policy

Report infrastructure vulnerabilities using [GitHub private reporting](https://github.com/porkmagus/conan-exiles-legacy-server/security/advisories/new). Include the image revision, environment and reproduction steps. Remove credentials, IP addresses and player data from attachments. Report game, Wine or Steam tooling vulnerabilities to the corresponding maintainers.

The service keeps host RCON on loopback. Use a trusted local operator connection or a secure tunnel. Protect `.env`, the bind mount and backups. Compose environment variables and the game's INI files are visible to operators with host or Docker access. Neither the game binaries nor user secrets belong in image builds. The game may write credentials or operator messages to its raw logs.

Once enabled, releases target the newest tested Wine candidate. Ubuntu packages refresh weekly and Wine stays pinned until a new compatibility run. Funcom's Legacy game update policy is separate from container and operating-system maintenance.
