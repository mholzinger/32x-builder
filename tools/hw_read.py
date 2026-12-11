#!/usr/bin/env python3
"""Read the in-ROM HUD counters off a real MiSTer, in one command.

Why this exists.  Headless ares prices WORK (what got cheaper); only the
hardware prices DELIVERY (whether a frame arrived sooner), and the two
disagree -- the 68K text batch read +20% delivered frames in ares and exactly
zero on hardware, because the saving fell into the vblank wait.  Arbitrating
that used to be ten minutes of scp, mgl editing, /dev/MiSTer_cmd pokes and
squinting at a PNG.  This does the same thing in one call and decodes the
digits with the project's own font, so a misread is an error rather than a
wrong number.

What it does: patch the bench flags into a copy of the ROM, copy it to the
MiSTer, write a launcher, load the core, wait for the pose to settle, take N
screenshots, copy them back, decode the HUD rows, and tidy up after itself.

  make hw-read SCENE=4
  tools/hw_read.py --scene 4 --set PIN_SPLIT=1 --samples 5
  tools/hw_read.py --rom rom/release/backrooms-build-138.32x --keep

The ROM must reach the bench pose with no pad input, which is what
GAMEPLAY_BENCH plus METRICS_AT_BOOT do.  Both are set for you.
"""
import argparse
import importlib.util
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The HUD fields this reads, as (label, row, first digit column, digits).
# Columns come from the HwMdPuts call sites in sh_src/m_main.c: T/H/S start at
# column 16 of row 0 in a 8-char stride, row 1 is a 9-char stride from column
# 0, row 26 an 8-char stride.  A Genesis plane cell is 8x8 pixels and the
# screenshot has no border, so pixel (x, y) = (col * 8, row * 8).
FIELDS = [
    ('T',  0, 18, 5), ('H',  0, 26, 5), ('S',  0, 34, 5),
    ('HU', 1,  3, 5), ('SW', 1, 12, 5), ('ID', 1, 21, 5), ('OD', 1, 30, 5),
    ('C', 26,  2, 5), ('G', 26, 10, 5), ('R', 26, 18, 5), ('W', 26, 26, 5),
    ('F', 26, 34, 2),
]


def md_digit_templates():
    """Genesis font digit tiles, as 8 rows of 8 bits each.

    md_src/font.s stores 4bpp rows as .long words; a pixel is set when its
    nibble is non-zero.  Tiles 2..11 hold '0'..'9' (see NextChr in mars.c).
    """
    rows = re.findall(r'\.long\s+0x([0-9a-fA-F]{8})',
                      (ROOT / 'md_src/font.s').read_text())
    out = {}
    for d in range(10):
        tile = rows[(d + 2) * 8:(d + 3) * 8]
        out[str(d)] = [sum(bool(int(r, 16) & (15 << (4 * (7 - i)))) << (7 - i)
                           for i in range(8)) for r in tile]
    return out


def decode(path, fields, templates):
    """Decode every field in one screenshot, or raise on an ambiguous read.

    The text colour is not known ahead of time (palette index, and the HUD
    shares the plane with the game), so every colour in the image is tried and
    the one that explains all the digits exactly is the answer.  An exact
    match is a strong check: 0 mismatched pixels across ~60 glyph cells
    happens for the right colour and for nothing else.
    """
    from PIL import Image
    im = Image.open(path).convert('RGB')
    px = im.load()
    palette = sorted(im.getcolors(1 << 24), reverse=True)[:16]
    best = None
    for _, colour in palette:
        total, vals = 0, {}
        for name, row, col, n in fields:
            text = ''
            for k in range(n):
                scores = []
                for ch, tile in templates.items():
                    err = 0
                    for yy in range(8):
                        for xx in range(8):
                            on = bool(tile[yy] & (128 >> xx))
                            if (px[(col + k) * 8 + xx, row * 8 + yy] == colour) != on:
                                err += 1
                    scores.append((err, ch))
                scores.sort()
                if scores[0][0] == scores[1][0]:
                    total += 1000          # ambiguous: this colour is wrong
                total += scores[0][0]
                text += scores[0][1]
            vals[name] = int(text)
        if best is None or total < best[0]:
            best = (total, vals)
    if best[0] != 0:
        raise SystemExit(f'{path.name}: no exact glyph match (error {best[0]}); '
                         'wrong HUD layout, or the HUD was not up')
    return best[1]


def ssh(host, script, timeout=180):
    r = subprocess.run(['ssh', '-o', 'ConnectTimeout=8', '-o', 'BatchMode=yes',
                        host, script], capture_output=True, text=True,
                       timeout=timeout)
    if r.returncode:
        raise SystemExit(f'ssh {host}: {r.stderr.strip() or r.stdout.strip()}')
    return r.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rom', type=Path, default=ROOT / 'rom/backrooms.32x')
    ap.add_argument('--host', default='root@mister.office.local')
    ap.add_argument('--scene', type=int, default=4,
                    help='DIAG_GAMEPLAY_BENCH scene (default 4)')
    ap.add_argument('--set', action='append', default=[], metavar='FLAG=N',
                    help='extra DIAG_* flag, repeatable')
    ap.add_argument('--samples', type=int, default=3)
    ap.add_argument('--settle', type=int, default=25, metavar='S',
                    help='seconds between core load and first screenshot')
    ap.add_argument('--interval', type=int, default=6, metavar='S')
    ap.add_argument('--out', type=Path, help='keep the screenshots here')
    ap.add_argument('--keep', action='store_true',
                    help='leave the ROM, launcher and screenshots on the MiSTer')
    ap.add_argument('--label', default='hw-read',
                    help='name for the remote ROM, launcher and screenshots')
    args = ap.parse_args()

    baseline = _load('baseline', ROOT / 'tools/baseline.py')
    diag = baseline.diag_indices()[0]
    flags = {'GAMEPLAY_BENCH': args.scene, 'METRICS_AT_BOOT': 1}
    for s in args.set:
        name, _, value = s.partition('=')
        flags[name] = int(value, 0)

    out = args.out or Path(f'/tmp/hw-read-{args.label}')
    out.mkdir(parents=True, exist_ok=True)
    arm = out / f'{args.label}.32x'
    arm.write_bytes(baseline.patch(args.rom.read_bytes(), diag, flags))
    print(f'{args.rom} + {flags}')

    games = ssh(args.host, 'for n in 0 1; do d=/media/usb$n/Games/S32X; '
                           'grep -q " /media/usb$n " /proc/mounts && [ -d "$d" ] '
                           '&& echo "$d" && exit 0; done; exit 1').strip()
    usb = games.split('/')[2]            # usb0 or usb1, for the launcher path
    shots = '/media/fat/Screenshots/S32X'
    mgl = f'/media/fat/{args.label}.mgl'
    rom = f'{games}/{args.label}.32x'
    print(f'==> {args.host}:{rom}')
    r = subprocess.run(['scp', '-o', 'ConnectTimeout=8', str(arm),
                        f'{args.host}:{rom}'], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'scp: {r.stderr.strip()}')

    before = set(ssh(args.host, f'ls {shots} 2>/dev/null').split())
    launcher = ('<mistergamedescription>\\n<rbf>_Console/S32X</rbf>\\n'
                f'<file delay="2" type="f" index="0" '
                f'path="../../../{usb}/Games/S32X/{args.label}.32x"/>\\n'
                '</mistergamedescription>\\n')
    wait = args.settle + args.interval * args.samples + 15
    print(f'==> load, settle {args.settle}s, {args.samples} screenshots')
    ssh(args.host, f'printf {shlex.quote(launcher)} > {mgl}; '
                   f'echo "load_core {mgl}" > /dev/MiSTer_cmd; '
                   f'sleep {args.settle}; '
                   f'for i in $(seq {args.samples}); do echo screenshot > /dev/MiSTer_cmd; '
                   f'sleep {args.interval}; done', timeout=wait + 30)
    new = sorted(set(ssh(args.host, f'ls {shots}').split()) - before)
    if len(new) < args.samples:
        raise SystemExit(f'expected {args.samples} screenshots, the MiSTer wrote '
                         f'{len(new)}: {new}')

    for name in new:
        r = subprocess.run(['scp', '-o', 'ConnectTimeout=8',
                            f'{args.host}:{shots}/{name}', str(out)],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'scp {name}: {r.stderr.strip()}')
    if not args.keep:
        ssh(args.host, f'rm -f {rom} {mgl} ' +
                       ' '.join(f'{shots}/{shlex.quote(n)}' for n in new))

    templates = md_digit_templates()
    rows = [decode(out / n, FIELDS, templates) for n in new]
    names = [f[0] for f in FIELDS]
    print()
    print('  ' + ' '.join(f'{n:>6s}' for n in names))
    for v in rows:
        print('  ' + ' '.join(f'{v[n]:6d}' for n in names))
    mid = {n: sorted(v[n] for v in rows)[len(rows) // 2] for n in names}
    print('  ' + ' '.join(f'{mid[n]:6d}' for n in names) + '   <- median')
    print(f"\n  HU {mid['HU']} ticks = {mid['HU'] * 5.563 / 1000:.2f} ms, "
          f"frame T {mid['T']} = {mid['T'] * 5.563 / 1000:.1f} ms "
          f"({mid['T'] / 2996:.1f} vblanks)")
    print(f'  screenshots: {out}')


if __name__ == '__main__':
    main()
