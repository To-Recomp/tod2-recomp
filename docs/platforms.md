# Findings

Per milestone. Facts about the game's own files are described, never copied.

## M0: first translation (ps2-jp)

- `ps2-analyze`: `VENUS.ELF` entry `0x00100008`, code `0x100000-0x3afc84`, 9871 functions, 99.0 % of the segment reached, 574 jump tables resolved, 4 unresolved indirect jumps, 0 invalid words. `ps2-gen` takes 0.3 s; the runner builds in 50 s with 4 jobs.
- `SLPS_251.72` is a boot program (2509 functions) that runs but shows nothing in 40 s headless.
