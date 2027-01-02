# Tales of Destiny 2 recomp

## Language

- **Release**: one platform and one region (`ps2-jp`, `ps2-jp-best`, `ps2-asia`, `ps2-kr`); the unit the launcher installs. Listed in `dumps.toml`.
- **Dump**: a file the player owns that holds a release; `retail` (Redump verified) or `patch` (a fan-patched image of a retail one).
- **Game executable**: the file `SYSTEM.CNF` names (`SLPS_251.72` on `ps2-jp`). Plain statically linked R5900 ELF with 75 overlay segments, no symbols, about 2.5k functions in the resident part.
- **Overlay**: a group of code (menus, battles, field events, dungeons, mini games) the game loads into the region above its resident part from the archive; the ELF declares them (`.DVP.ovlytab`) but holds none of their bytes.
- **FILESYS**: `FILESYS.IRX`, the IOP module that reads the FPB archives and starts the other IOP modules; runs on the IOP processor of `ps2rt`.
- **VENUS.ELF**: a second program on the first Japanese disc (network, HDD and virtual-image client); not the game, not translated (ADR 0001).
- **FPB**: the game's two big archives, `FILE.FPB` (game data, compressed, addressed by byte offset and size) and `MOVIE.FPB` (movies), read by sector from the disc at run time.
- **Instance**: the player's folder that a prepare step fills for one release.
- **Toolkit**: the sources of the runtime (`ps2recomp`) the game is built with; ours, nothing game-derived.

## Rules

- Nothing derived from a game is committed: no ROM, no executable, no disassembly, no extracted data. Hashes in `dumps.toml` and `config/rom.sha1` are the only game-related facts.
- No decryption code or keys (collection rule).
- Per-game facts (entry points, patches, overlays) live in `config/`; the CPU front end and the runtime live in `ps2recomp` and stay game-agnostic.
