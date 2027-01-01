# Findings

Per milestone. Facts about the game's own files are described, never copied. Numbers come from runs of `scripts/ps2-scratch.sh` with the `ps2recomp` branches of PRs #94 to #100, #103, #104, #107, #109, #114, #116, #118 and #123 (To-Recomp/ps2recomp), headless on Linux.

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
- The IPU errors were not the IPU's (ps2recomp#110, PR #114). The player (EE code) keeps the movie's elementary stream in a ring of 256 blocks of 2 KB (a table of 256 `ref` tags, filled in order) and feeds channel 4 with a chain that ends on a `refe` tag at the last valid block; to continue it reads D4_TADR and starts the next chain there. `ps2rt` left TADR at tag + 16 + QWC*16 after a `refe` instead of tag + 16, so the next chain started 128 blocks (256 KB) too far, in blocks that held a later part of the stream. Found by `game_run --ipu-trace` (commands, channel 4 segments and the bytes the IPU took) and a byte comparison of that stream with the one ffmpeg demultiplexes from `MOVIE.FPB`: they agree until the first chain restart. Also fixed: a CHCR write with STR set while the old channel 4 transfer still had quadwords queued delivered them first (the rest of a 430 KB frame that the player sends for colour conversion, in two CSC commands of 1023 and 97 macroblocks, reached the bitstream parser).
- The strip of stale picture on the right (x 576 to 640, ps2recomp#115) was not the IPU either. The player converts a frame in two chunks from a DMAC channel 3 handler: 1023 macroblocks, then the 97 left (the frame is uploaded to the GS with 28 macroblocks per row, so the last 97 are the right-hand columns of the picture). The kernel held a channel 3 completion that came while the channel was masked and fired it when the player enabled the channel, after the player had acknowledged D_STAT: the handler counted that stale completion as the end of the first chunk and never started the second (46 of 507 frames converted both chunks). The kernel now drops a held completion when its status bit is written back (PR #116).
- Now: 0 decode errors, both chunks in 507 of 507 frames to 25 s, the picture at 24.9 s within rounding of ffmpeg's frame over the whole width (by eye and by a mean difference per column). Not yet confirmed by the owner, audio and pacing of the movie not examined.

- After the movie (guest time, no input): the first movie plays about 260 s of guest time (4017 frames, 0 decode errors), then the title menu (NEW GAME, CONTINUE, CUSTOM, PREVIEW) appears on black and waits; after about 100 s idle the game plays a second movie (attract mode).
- Why the menu ignored the pad (ps2recomp#117, PR #118): `ps2rt` wrote `modeConfig = 1` in the pad record of every pad. libpad's `scePadInfoAct` answers 0 below 2, so the game's own pad setup (a state machine per pad, stride 448 bytes, state at +268) took its no-actuator branch and ended in a state whose poll returns 0: the game then used its idle buffer, while the record in EE memory did change (frame counter and buttons). With 2 the setup ends in the ready state and a held Cross shows in the game's pad word. Found by comparing the record, the game's pad struct and the game's `0x10b9e0` against ps2sdk's libpad.
- With the pad working: Start during the first movie skips it (about 150 s of guest time to the menu), Up moves the cursor, Circle (this is the Japanese release: Circle confirms) selects NEW GAME. With CONTINUE (the default), the game calls the menu overlay at `0x0029bb00`; with NEW GAME, a movie and then the overlay at `0x002aea80`.
- Seen, not examined: on the title screen the logo area (a 512x208 rectangle at the top) shows a dark garbled texture and a grey box sits at the bottom left; the menu text and the star field draw correctly. Not yet known whether it is a texture format, a CLUT or an upload problem, or a picture that the overlay would draw.

Next, in order: what the game draws after NEW GAME (below, "Overlays"), then the title logo texture.

### Overlays

What the executable declares (75 overlay segments, `.DVP.ovlytab`) holds no bytes, and the game does not load them the way a first reading of `FILESYS` suggests:

- `FILE.FPB` is an archive of about 9000 files addressed by id. The table that turns an id into a place is in the executable's data (`0x1dc320` on `ps2-jp`): one word per id, the byte offset in the bits above 6 and the padding after the file in the low 6 bits; a file ends where the next id starts, less its padding. Most files are LZSS streams (9-byte header: type, compressed size, size; types 1 and 3, the ring buffer starts at `0xfee` and `0xfef`, type 3 adds a run-length code for a nibble of 15; `FILESYS.IRX` at `0x4000` and `0x4370` is the decoder) or `SCPK` containers. The overlays are not compressed: each is a raw range of the archive, the code as the game runs it.
- The game loads them itself. At start-up and at each menu change it asks `FILESYS` (SIF command 0) for files by id into buffers in EE memory; when it needs the overlay it copies the bytes to the load address (`f_00167850`, `f_00167bf0`). The menu overlays are rows 2 to 22 of a table at `0x1f7520` in the executable: `{count, file id, load address, entry}`, 19 different files from id `0x1a8e`, all but one loaded at `0x0029bb00` (so they share one address range), `0x1a9a` at `0x002ab400`.
- `tools/overlay_lines.py` prints the `overlay` lines of `config/ps2-jp.cfg` from the executable's two tables (`ps2-gen` reads the bytes from the disc: `offset=` and `size=` take a range of `FILE.FPB`, `base=` is the load address). Another release only needs the two table addresses.
- The NEW GAME overlay is not in that table: file id `0x18a0` (`0x3a850` bytes, code for `0x002aea80` on). Found by following the run: the stop message names the address, `game_run --dump-mem stop ADDR BYTES FILE` writes what the game has loaded there, and the file whose first bytes match is the one. Raw code files in the archive (first words `addiu sp`, many `jr ra`) are few: ids `0x1817`, `0x18a0`, `0x1f77` (the same size as an LZSS-packed file at the start of the archive's data: `0x5368c`) load near `0x002aea80`; `0x2324` to `0x2326` near `0x002ba000`. The other overlays (battle, field events, dungeons) are probably LZSS files; their table is not found yet.

With the 19 menu overlays and file `0x18a0` registered, CONTINUE runs the load menu (the text says there is no save data; Japanese release), and NEW GAME plays its movie and runs the overlay at `0x002aea80`: the run no longer stops. After that the screen is black with a few dark red shapes and stays so (the overlay redraws every frame and waits for the GIF DMA; the profile shows it in its own code, not stuck). What it should draw, and the other overlays, come next.

## Reproduce

```
scripts/ps2-scratch.sh ps2-jp "Tales of Destiny 2 (Japan, Asia).iso"
/var/tmp/tod2-ps2-jp/build/gen/game_run /var/tmp/tod2-ps2-jp/gen/SLPS_251.72 --iso "Tales of Destiny 2 (Japan, Asia).iso" --headless --timeout 20 --screenshot 18 out.png --iop-log
```
