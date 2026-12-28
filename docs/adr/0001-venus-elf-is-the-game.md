# 0001: translate the game executable, not the boot executable

Status: accepted (M0)

## Context

`ps2-jp` (SLPS-25172) carries two ELFs. `SYSTEM.CNF` boots `SLPS_251.72` (1.2 MB, about 2.5k functions found), which names `cdrom0:\VENUS.ELF` (it is the only other program on the disc) (3.7 MB, about 9.9k functions): its C++ class names are the game's (battle, field map, menu), with the sound middleware, memory card and pad code. The later releases (`ps2-asia`, `ps2-kr`, `ps2-jp-best`) have no `VENUS.ELF` on the disc.

## Decision

1. `ps2-gen` translates the game executable and `game_run` starts it directly with `--iso`; the boot executable is not translated. The EE kernel does not implement `LoadExecPS2`/`ExecPS2`.
2. Releases without a separate game executable are handled when their layout is understood (their `FILE.FPB`).

## Consequences

- The IOP state the boot executable would leave (modules, `IOPRP243.IMG`) is left to what the game executable loads itself; a difference shows up as a missing RPC server and is fixed in the runtime.
