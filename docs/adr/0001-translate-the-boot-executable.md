# 0001: translate the boot executable; VENUS.ELF is not the game

Status: accepted (M1)

## Context

`ps2-jp` (SLPS-25172) carries two ELFs. `SYSTEM.CNF` boots `SLPS_251.72` (1.2 MB). `VENUS.ELF` (3.7 MB, about 9.9k functions) is a second program: it reads `\VIMAGE\*.BIN`, has a network and HDD client (`venus_request`, `HDD0_*`, `pfs`) and its own sound-middleware copy, and the later releases (`ps2-asia`, `ps2-kr`, `ps2-jp-best`) no longer have it on the disc.

`SLPS_251.72` is the game: its ELF carries 75 overlay segments (`mnu_*` menus, `battle_b001..b016`, `fld_event_*`, `dungeonA/B/M`, `airshipM`, `minigame1..3`, `3dfield`, `2dmap`, built with Sony's `dvp` overlay linker: `.DVP.ovlytab`) of which the executable holds only the text of the resident part (0x98860 bytes of `.text`, 0x1dce0 of VU code). At start-up it reboots the IOP with `IOPRP243.IMG` and loads `FILESYS.IRX`, Namco's archive reader: that module reads `FILE.FPB` and `MOVIE.FPB` through the drive's own `cdvdman` functions and starts the other IOP modules (sound, `MAINSYSTEM`) out of the archive. The game's data and overlays live in `FILE.FPB`, compressed.

An earlier reading of this repository (M0) took `VENUS.ELF` for the game because of its C++ class names; they belong to the shared engine code. `game_run VENUS.ELF` reaches a black screen after loading a sound bank and waits for a state nothing sets.

## Decision

1. `ps2-gen` translates `SLPS_251.72`; `game_run` starts it with `--iso`. `VENUS.ELF` is not translated.
2. The overlays are translated from the archive when their bytes can be read at generation time (see the findings, "overlays").
3. `FILESYS.IRX` runs on the IOP processor of `ps2rt` as it is; the runtime provides the `cdvdman` and `modload` functions it imports.

## Consequences

- No game executable other than the one `SYSTEM.CNF` names is needed for any release.
- Every release has the same shape (boot executable, `FILESYS.IRX`, `FILE.FPB`); a release's differences (`SCAJ_200.28`, `SCKA_200.08`, `SLPS_725.02`) are told apart by hash.
