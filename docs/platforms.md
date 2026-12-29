# Findings

Per milestone. Facts about the game's own files are described, never copied. Numbers come from runs of `scripts/ps2-scratch.sh` with the `ps2recomp` branches of PRs #94 to #100, #103, #104, #107 and #109 (To-Recomp/ps2recomp), headless on Linux.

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
- Then the EE binds `0x80000901`. The module that serves it is `multitap_manager` (stock, version 2400, which registers `0x80000901` to `0x80000903`): SDK 2.4's libmtap binds one id per call. Served natively as one id per call (#101; the reply layout is the old `0x80000900` handler's, [INFERENCE] that it fits this program), the program binds 901, 903, 904, 905, calls them (function numbers 1, 3, 5, equal to the id minus `0x80000900`), opens the pads and starts `mcserv` (request `0xfe`, then `0x01` getinfo on the virtual card). 150 uploads to video memory (1.18 MB) happen, no primitive is drawn yet, the screen is black.
- Clock: the wrap at 8.3 s of guest time was in `ps2rt`, not in the game: device reads of an interrupt handler lowered the budget of the interrupted thread (nothing checked it until the handler ended; 16000 handler calls reached INT_MIN) and `Kernel::charge` then moved the clock back (ps2recomp#105, PR #107). Guest time is now monotonic (743 s reached in 40 s of wall time, 6.3x real time).
- Register 8: the EE sets it itself, 2 to 5 during the module loading (0.18 to 0.33 s), then 6 at 1.947 s, 7, 8, 9 by 2.2 s. The 6 follows the last `mcserv` request 0x01 (memory card info, 1.852 s) by 0.1 s: the start-up waits for the card check. `MAINSYSTEM` on the IOP waits for that 6; the IOP side was never the blocker.
- After that (2.2 s): the EE sends more module-load commands, then streams the first movie from `MOVIE.FPB` (lsn 87440 on, 32, 64 and 96 sector reads; MPEG-2 program stream, 640x448, fades in from black: ffmpeg reads its first 30 frames as black to near-black) while the IPU decodes, from about 8.3 s of guest time.
- Why the stream stopped at 8.4 s: a handler on the EE (function `0x1715c8`, a wait on a DMA channel's STR bit with a 16 M iteration timeout) ran with a budget of 2^30 polls and no slices; the channel completes only when the kernel advances the devices, which never happened inside the handler, so the spin skip charged the whole budget: 10.7 s of guest time per call (ps2recomp#108, PR #109: handlers run in slices like threads). The stream now reads until 9.37 s.
- Now: the movie decoder thread (priority 96) ends at about 9.4 s. The IPU counts 9 decode errors from the first P picture on (invalid macroblock_address_increment at the very first macroblock: the stream position is wrong already; ps2recomp#110). 47 CSC commands output almost only black, as the frames are, so the screen shows nothing yet either way. Not green.

Next, in order: ps2recomp#110 (compare the command stream of the first P picture with ffmpeg's parse), then what the game does after the movie (profile and IOP log after 9.4 s: only SIF command 2 every 21 s), then the first overlay.

### Overlays

The overlays' code is inside `FILE.FPB`, compressed; `ps2-gen` cannot read it from the disc at generation time without the decompressor. Options, to decide when the first overlay is reached: port the decompressor `FILESYS.IRX` carries into a tool (a persistent, game-agnostic `tools/` helper per the collection rules), or let `ps2rt` register overlays at run time from memory after the game itself decompressed them.

## Reproduce

```
scripts/ps2-scratch.sh ps2-jp "Tales of Destiny 2 (Japan, Asia).iso"
/var/tmp/tod2-ps2-jp/build/gen/game_run /var/tmp/tod2-ps2-jp/gen/SLPS_251.72 --iso "Tales of Destiny 2 (Japan, Asia).iso" --headless --timeout 20 --screenshot 18 out.png --iop-log
```
