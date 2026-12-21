# Real Legacy runtime and parser evidence

Probe host on December 21, 2026: Windows 11 Enterprise 10.0.26300, Intel Core i9-14900K (32 logical CPUs), 68,399,415,296 bytes RAM. Python 3.15. Windows native tests executed the pinned depot's Win64 Shipping executable directly. They establish the game contract before testing the Wine container.

## Windows acquisition and game probes

The commands in [acquisition](acquisition.md) installed the Windows depot into a disposable temporary directory. Run the reusable Windows probe against that freshly downloaded depot and a free loopback port range.

```powershell
python bench/windows-probe.py <clean-depot> 54770 <path-to-rcon.exe>
```

- Vanilla reached A2S in **44.6 s**. The reply contained `HamCult-Legacy-Probe`, `The Exiled Lands`, an empty folder, `Conan Exiles` and an empty version field. The server log identified build `ue415-dw-osl-CL-2044312.0`, Engine `4.15.3-2044312+ue415-dw-osl`, Net CL `2044312` and WindowsServer configuration. It created `game.db` plus UE4 database backup/copy files. A simple initial RCON probe did not authenticate.
- The second run used the official gorcon CLI 0.10.3 and Legacy-tagged Pippi and Exiles Fishing. A2S arrived after **46.0 s**, with the password flag set by `Engine.ini` in `[OnlineSubsystem]`. A correct RCON password returned status 0 and `Idx | Char name | Player name | User ID | Platform ID | Platform Name`. An incorrect password returned status 1 and an authentication error. Local RCON listened on `127.0.0.1:54773` with the probe's loopback multihome argument.
- Both game runs accepted Windows console Ctrl-C and exited with status 0. The post-interrupt game log included `LogExit: Preparing to exit.`, `LogExit: Game engine shut down` and `LogExit: Exiting.`. The vanilla world's main DB had a final write at shutdown. The probes did not play through a saved progress check or test signal delivery through Wine.
- A warm Windows run on the disposable modded world reached A2S in **40.0 s**, authenticated via RCON, preserved `[LegacyProbe] CustomKey=retained`, and exited 0. An offline `PRAGMA quick_check(1)` returned `ok`. Both mods registered again with the same order using container-style nested `ID\content-probenested\file.pak` paths.
- The two-item Windows modlist contained `*880454836\Pippi.pak` and `*3695456926\JaarFishing.pak` in that order. The log mounted both PAKs and registered controllers in the same order. The Workshop fetches used `DepotDownloader.exe -app 440900 -pubfile ID -dir scratch -validate`; output identified item manifests `4900369035769746925` (Pippi, 26,668,482 bytes installed) and `6079693655110046646` (Exiles Fishing Legacy, 153,780,529 bytes installed). The container uses one further generation directory in each path.
- A Workshop collection entry led to an Enhanced-only fishing download in an earlier scratch probe. The Legacy game rejected the PAK and exited. The item was removed from the scratch test set and replaced with the author's separately published Legacy item. The checked-in fixture comes from the verified Legacy pair. [Pippi Legacy listing](https://steamcommunity.com/sharedfiles/filedetails/?id=880454836) · [Exiles Fishing Legacy listing](https://steamcommunity.com/sharedfiles/filedetails/?id=3695456926)

The [redacted fixture](../../.github/scripts/fixtures/legacy-windows.log) records the Legacy format. Timestamps and message wording are preserved. The absolute temp directory was replaced where shown. Legacy can omit spaces around severity and can log mounts before adding active mod controllers. The parser uses a matching controller folder and PAK stem as a Workshop hint. An asset reference alone does not establish cause.

The installed Windows Legacy client reported the same `ue415-dw-osl-CL-2044312.0` and Net CL `2044312`. That identifies the matching client build. Its browser UI opened, but the first loopback direct-connect attempt ended before submission when the client window disappeared.

## Parser load replay

```sh
python bench/replay.py --seconds 30 --rate 4000
python bench/replay.py --seconds 30 --rate 12000
```

| Lines | Elapsed | Write and parse CPU, one core | Maximum poll | Process peak RSS | Summary lines |
| --- | --- | --- | --- | --- | --- |
| 120,000 | 30.001 s | 8.385% | 93.8 ms | 23,804 KiB | 3 |
| 360,000 | 30.001 s | 26.197% | 281.2 ms | 27,388 KiB | 3 |

Both runs reached the fatal replay sentinel and exited 0. These are single in-process Windows replays using real warning text from the fixture. CPU includes replay writes and RSS includes the Python interpreter. Counts and timings do not establish overhead during a running Legacy game. For like-for-like live trials supply two explicitly qualified Legacy images to `bench/pairs.sh` on a dedicated Linux Docker host. It alternates order, isolates volumes and records Docker stats for CPU, memory, network and disk. Tick/FPS requires trustworthy game telemetry.
