# Legacy depot verification

Observed December 21, 2026.

| Identity | Value |
| --- | --- |
| Dedicated server Steam app | `443030`, shared with Enhanced |
| Branch | `conan-exiles-legacy` |
| Branch build | `24269196` |
| Windows x64 depot and manifest | `443031` / `150091534874992432` |
| Linux depot on this branch | `443032` / `3199714172864163068`, zero bytes in Steam app metadata |
| Client and Workshop app | `440900` |
| Steam access tested | Anonymous, no branch password |

Funcom designates the Steam client’s **Conan Exiles Legacy** entry in **Properties → Game Versions & Betas** as its UE4 release. Its dedicated-server launcher maintainer identifies the explicit UE4 branch and the public default as UE5. The tool uses the lower-case name reported by Steam. The branch build and empty Linux depot came from Steam app metadata. [Funcom Enhanced FAQ](https://www.conanexiles.com/enhanced/) · [Funcom launcher notes](https://forums.funcom.com/t/conan-exiles-dedicated-server-launcher-official-version-1-10-0-beta/21699?page=165) · [SteamDB branch table](https://steamdb.info/app/443030/depots/) · [Steam app metadata mirror](https://api.steamcmd.net/v1/info/443030)

## Reproduce

Use a fresh scratch working directory and the official [DepotDownloader 3.4.0 release](https://github.com/SteamRE/DepotDownloader/releases/tag/DepotDownloader_3.4.0). Commands below use the Windows executable. On Linux use the corresponding `./DepotDownloader` binary.

```powershell
.\DepotDownloader.exe -app 443030 -branch conan-exiles-legacy -depot 443031 -os windows -osarch 64 -manifest-only -dir probe
.\DepotDownloader.exe -app 443030 -branch conan-exiles-legacy -depot 443031 -manifest 150091534874992432 -os windows -osarch 64 -dir clean -validate
Get-FileHash clean/ConanSandbox/Binaries/Win64/ConanSandboxServer-Win64-Shipping.exe -Algorithm SHA256
(Get-Item clean/ConanSandbox/Binaries/Win64/ConanSandboxServer-Win64-Shipping.exe).VersionInfo
```

The manifest-only command exited 0, reported `Using app branch: 'conan-exiles-legacy'.`, and produced `manifest_443031_150091534874992432.txt` dated July 18, 2026 01:41:04 UTC. The clean command exited 0 with 2,130,836,656 downloaded bytes and 4,460,672,682 uncompressed bytes (about 1.98 GiB and 4.15 GiB). The Windows downloader ZIP had SHA-256 `41c9e9f0df54b3ad02e67a11726756e5c73283bd7c2e1b04acfa5ae4c2ed3767` as observed from the upstream GitHub asset.

The runtime inventory contains the 388 regular manifest files outside the mutable `ConanSandbox/Saved` directory, with their Steam-listed sizes. All 388 matched the clean download. The shipping executable, bundled Steam client library and UFS manifest are additionally fingerprinted. To regenerate the inventory from the manifest-only report, read the five whitespace-delimited columns, keeping the full path in the final column, discard flag `40` (directory) and `ConanSandbox/Saved/` entries, normalize path separators and emit `size<TAB>path` in path order.

| Downloaded file | Evidence |
| --- | --- |
| `ConanSandbox/Binaries/Win64/ConanSandboxServer-Win64-Shipping.exe` | 96,280,936 bytes, product 1.1.0.0, file 0.1.0.0, SHA-256 `0974a7b1902d87b0c0d5d1ceff28f4b2aa1f3edf86022f6a1b24ad3580dd1ad6` |
| `ConanSandboxServer.exe` | 426,856 bytes, SHA-256 `8f64098fb949331f4b507cf89115e64ffa41839737766155df902bee624435fc`; bundled launcher used by `StartServer.bat` with `-log` |
| `Engine/Binaries/ThirdParty/Steamworks/Steamv157/Win64/steamclient64.dll` | SHA-256 `febeca3044f22dede97ac296d6babb08ecce6386caed0a582ffa82159487b985` |
| `ConanSandbox/Binaries/Win64/steam_appid.txt` | `440900` |
| `ConanSandbox/Config/DefaultEngine.ini` | Server default `/Game/Maps/ConanSandbox/ConanSandbox`; Siptah listed as `/Game/DLC_EXT/DLC_Siptah/Maps/DLC_Isle_of_Siptah` |
| `ConanSandbox/Saved` | Bundled `sqlite3.exe`, `CheckGameDB.bat` and readme identify `game.db` as a SQLite world database |

## Client compatibility check

Select the Legacy client branch in Steam app `440900`. In a disposable server world, compare the client and server game builds and complete one real direct connection using the game UDP port. Confirm server browser listing separately using the query port. A Steam query response alone establishes server query readiness.
