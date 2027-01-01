#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prints the `overlay` lines of config/<release>.cfg for the code files the game loads from FILE.FPB.

The game executable holds two tables (addresses differ per release, they are arguments here):
  * the file table (--toc): one u32 per file id, the byte offset of the file in the archive in the bits above 6 and the padding that
    follows the file (0..63) in the low 6 bits; a file ends where the next id starts, minus its padding;
  * the overlay table (--table): 16-byte rows {count, file id, load address, ...}; the row number is what the game passes to its
    overlay loader (`f_00167bf0`), which copies the file to the load address.

Usage: overlay_lines.py EXECUTABLE.ELF --archive FILE.FPB --toc 0x1dc320 --table 0x1f7520 --rows 2-22

EXECUTABLE.ELF is the game executable: `ps2-gen - OUT --iso GAME.ISO --config ...` writes it to OUT. Nothing here reads the disc
image: the lines only hold offsets and sizes.
"""
import argparse
import struct
import sys


def load_segments(path):
    data = open(path, "rb").read()
    if data[:4] != b"\x7fELF":
        sys.exit(f"{path}: not an ELF")
    phoff, = struct.unpack_from("<I", data, 0x1C)
    phentsize, phnum = struct.unpack_from("<HH", data, 0x2A)
    segs = []
    for i in range(phnum):
        _t, off, vaddr, _p, filesz, _m = struct.unpack_from("<6I", data, phoff + i * phentsize)
        if filesz:
            segs.append((vaddr, off, filesz))
    return data, segs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("elf")
    ap.add_argument("--archive", required=True, help="the archive's path on the disc, as written in the config (FILE.FPB)")
    ap.add_argument("--toc", required=True, type=lambda s: int(s, 0))
    ap.add_argument("--table", required=True, type=lambda s: int(s, 0))
    ap.add_argument("--rows", required=True, help="FIRST-LAST rows of the overlay table")
    ap.add_argument("--prefix", default="file", help="overlay name prefix; the file id in hex follows")
    args = ap.parse_args()

    data, segs = load_segments(args.elf)

    def word(vaddr):
        for base, off, size in segs:
            if base <= vaddr and vaddr + 4 <= base + size:
                return struct.unpack_from("<I", data, off + vaddr - base)[0]
        sys.exit(f"0x{vaddr:x} is not in a segment of the executable")

    first, last = (int(x, 0) for x in args.rows.split("-"))
    seen = {}
    for row in range(first, last + 1):
        _count, file_id, dest = (word(args.table + 16 * row + 4 * k) for k in range(3))
        start, following = word(args.toc + 4 * file_id), word(args.toc + 4 * (file_id + 1))
        offset = start & ~63
        size = (following & ~63) - offset - (start & 63)
        if not file_id or not dest or size <= 0:
            sys.exit(f"row {row}: file id 0x{file_id:x}, address 0x{dest:x}, size {size}: not an overlay row")
        key = (file_id, dest)
        if key in seen:
            continue
        seen[key] = row
        print(f"overlay {args.prefix}_{file_id:04x} {args.archive} offset=0x{offset:x} size=0x{size:x} base=0x{dest:x}  # row {row}")


if __name__ == "__main__":
    main()
