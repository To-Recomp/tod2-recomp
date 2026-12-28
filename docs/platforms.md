# Findings

Per milestone. Facts about the game's own files are described, never copied. Numbers come from runs of `scripts/ps2-scratch.sh` with the `ps2recomp` branches of PRs #94 to #100 (To-Recomp/ps2recomp), headless on Linux.

## M0: the discs (ps2-jp)

| File | Size | What it is |
| --- | --- | --- |
| `SLPS_251.72` | 1.27 MB | the game: R5900 ELF, entry `0x100008`, `.text` `0x100000-0x198860`, VU code `0x198860-0x1b6540`, 75 overlay segments from `0x29baf0` (no bytes in the file) |
| `VENUS.ELF` | 3.7 MB | not the game (ADR 0001): network/HDD client, runs to a black screen |
| `IOPRP243.IMG`, `FILESYS.IRX` | 253 KB, 41 KB | IOP image the game reboots to, and Namco's archive reader |
| `VIRX/*`, `VIMAGE/*` | | used by `VENUS.ELF` only |
| `FILE.FPB`, `MOVIE.FPB` | 1.5 GB each | the game's archives |

`SCAJ_200.28` (Asia), `SCKA_200.08` (Korea) and `SLPS_725.02` (Best) are boot executables of the same shape, without `VENUS.ELF` and `VIRX/`.

## M1: boot, increment 1 (SLPS_251.72)

Run: `game_run SLPS_251.72 --iso ... --headless`.

- `ps2-analyze`: 2509 functions in the resident part, 0 invalid words, 0 unresolved indirect jumps. Generation 0.3 s, runner build 13 s.
- The game reboots the IOP with `IOPRP243.IMG` and then calls `sceSifLoadModule("FILESYS.IRX")`. Three things stopped it in turn, each fixed in `ps2recomp`:
  1. The loadfile init answered `3000`; the program expects `2430` (SDK 2.4.3, the image's name): it retried the load forever (#95).
  2. `FILESYS.IRX` imports 12 `cdvdman` functions and `modload` start/load; none existed on the IOP processor side (#97).
  3. The idle thread (priority 127) loops on `RotateThreadReadyQueue`; 0.02x real time until a yield with nothing else ready ended the slice (7.5x real time) (#96).
- Now: `FILESYS.IRX` finds `FILE.FPB` (`lsn 838649`) and `MOVIE.FPB`, reads the archive header, and the EE tells it by SIF command (module handler, command 0) to load 17 more IOP modules out of the archive (offset and size in bytes, compressed: `FILESYS` decompresses). Of those, `sio2man`, `multitap`, `mcman`, `mcserv`, `padman` are stock modules provided natively; `Sound_Device_Library`, `sdr_driver`, `SPU2_Synthesizer_Module`, `Midi_Sequencer_Module`, `SE_Sequence_Input_Module`, `snd_sys/ssq/str/ext/mex/out` and `MAINSYSTEM` run on the IOP processor and start (start function returns 0).
- Then the EE binds the SIF RPC server `0x80000901` and gets nothing, forever. No module has registered it yet (only `0x80000701`, the sound driver). 150 uploads to video memory (1.18 MB) happen, no primitive is drawn, the screen is black.

Next, in order: find who registers `0x80000901` (the `MAINSYSTEM` module's two threads wait in `DelayThread`; read its code from IOP memory), then the EE side of `FILESYS`'s own protocol; then the overlays.

### Overlays

The overlays' code is inside `FILE.FPB`, compressed; `ps2-gen` cannot read it from the disc at generation time without the decompressor. Options, to decide when the first overlay is reached: port the decompressor `FILESYS.IRX` carries into a tool (a persistent, game-agnostic `tools/` helper per the collection rules), or let `ps2rt` register overlays at run time from memory after the game itself decompressed them.

## Reproduce

```
scripts/ps2-scratch.sh ps2-jp "Tales of Destiny 2 (Japan, Asia).iso"
/var/tmp/tod2-ps2-jp/build/gen/game_run /var/tmp/tod2-ps2-jp/gen/SLPS_251.72 --iso "Tales of Destiny 2 (Japan, Asia).iso" --headless --timeout 20 --screenshot 18 out.png --iop-log
```
