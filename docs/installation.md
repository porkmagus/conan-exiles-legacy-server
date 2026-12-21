# Installation

Use Docker Engine with Compose v2 on a Linux amd64 host. The image runs the Windows Legacy server with WineHQ stable. The Windows Steam depot is pinned and downloaded at first boot. See [acquisition evidence](evidence/acquisition.md) for the exact build and download commands. First-start time depends on Steam throughput, storage and map initialization. The repository ships infrastructure only.

Follow the [README quick start](../README.md) with an empty `legacy-server-files` directory. Compose runs the service as `conan-exiles-legacy`. The entrypoint assigns an empty root-owned mount to `PUID:PGID`. For migrated or manually created directories, set host ownership or access permissions while the container is stopped. UID and GID must be positive and available inside the image. An in-use volume is locked and can run one server at a time.

## Network and cohosting

| Traffic | Protocol | Legacy host default | Legacy container | Enhanced host default |
| --- | --- | --- | --- | --- |
| Game and direct connection | UDP | 7787 | 7777 | 7777 |
| Peer/ping | UDP | 7788 | 7778 | 7778 |
| Steam query | UDP | 27025 | 27015 | 27015 |
| RCON | TCP | localhost:25585 | 25575 | localhost:25575 |

For public access, map or forward the three UDP ports to the Legacy host. Direct connect uses the published game port. Check A2S from a remote machine and check the in-game listing separately. The game reports its internal ports unless its backend detects the host mappings. Where peer or listing behavior depends on the advertised internal game port, align the host and game port pairs by changing the Compose target and the matching container environment variables together. The Legacy defaults keep the two stacks' published ports distinct. Assign each edition its own project, service and persistent directory.

## Images

The release candidate is built from the checked-out source. Once publication is enabled by the owner, `ghcr.io/porkmagus/conan-exiles-legacy-server:latest` and `:wine` will point to the tested Wine image. Versioned tags include the build date, commit and workflow run. Keep the registry digest for exact image rollback. Historical Docker Hub tags are outside this release contract.

The owner can set the `HAMCULT_LEGACY_PUBLISH` repository Actions variable to `true` after reviewing the acceptance matrix and authorizing the first release. Passing main merges and suitable weekly or manual runs then promote the saved Wine image that passed validation. Each promotion checks the main SHA before advancing its tags. Pull requests have read-only repository permissions and rehearse against a disposable registry.

## First-release smoke checks

1. Confirm the image's revision label and the Wine package pin. Start with a disposable bind mount and inspect `[UPDATE]` for the pinned manifest and `[READY]` for A2S.
2. Test a real Legacy client behind the intended network path. Verify direct connect, then query and browser listing from outside the host. Confirm a matching game build and that any join password works.
3. Check correct and incorrect RCON credentials. Join, make a disposable world change, stop, then verify the save confirmation and start again to verify persistence.
4. Exercise the listed Legacy Workshop examples on disposable data. Verify order, mount, backup and restore, and check both Compose and Arcane using their own project environment.
