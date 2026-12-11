#!/usr/bin/env python3
"""Stamp the real ROM end address into a built .32x cartridge header.

The Mega Drive header field at offset 0x1a4 declares the last valid cart
address.  mars_start.s cannot know the final image size, so it hardcodes
0x3fffff (4MB) and this script corrects it after the link.

Why it matters: the SH-2 side of the 32X BIOS reads that field at every cold
boot (BIOS 0x264) and sums ((end - 0x200) >> 1) + 1 words of ROM.  A 4MB
claim over a 1.4MB image means 2,096,896 iterations instead of 753,920,
about 1.1s of black screen instead of 0.4s.  The BIOS skips the sum
entirely when the header checksum word at 0x18e is zero (BIOS 0x260), which
mars_start.s now sets, so this stamp is correctness rather than speed - but
it keeps the header honest for flash carts and loaders that size the cart
from it, and it keeps the boot cost bounded if the checksum ever comes back.
"""
import sys
from pathlib import Path

SYSTEM_NAME = 0x100          # "SEGA 32X        "
CHECKSUM = 0x18E             # 2 bytes, big endian
ROM_START = 0x1A0            # 4 bytes, big endian
ROM_END = 0x1A4              # 4 bytes, big endian


def stamp(path: Path, quiet: bool = False) -> int:
    data = bytearray(path.read_bytes())
    if len(data) < 0x200:
        raise SystemExit(f'{path}: {len(data)} bytes is too small to hold a cart header')

    name = bytes(data[SYSTEM_NAME:SYSTEM_NAME + 8])
    if name != b'SEGA 32X':
        raise SystemExit(f'{path}: no SEGA 32X header at {SYSTEM_NAME:#x} (found {name!r})')

    start = int.from_bytes(data[ROM_START:ROM_START + 4], 'big')
    if start != 0:
        raise SystemExit(f'{path}: ROM start is {start:#x}, expected 0')

    want = len(data) - 1
    have = int.from_bytes(data[ROM_END:ROM_END + 4], 'big')
    checksum = int.from_bytes(data[CHECKSUM:CHECKSUM + 2], 'big')

    if have != want:
        data[ROM_END:ROM_END + 4] = want.to_bytes(4, 'big')
        path.write_bytes(data)

    if not quiet:
        words = 0 if checksum == 0 else ((want - 0x200) >> 1) + 1
        print(f'ROM end {have:#08x} -> {want:#08x} ({len(data)} bytes), '
              f'BIOS checksum words: {words}')
    return 0


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('-')]
    if len(args) != 1:
        raise SystemExit('usage: rom_header.py [-q] <image.32x>')
    return stamp(Path(args[0]), quiet='-q' in argv[1:])


if __name__ == '__main__':
    sys.exit(main(sys.argv))
