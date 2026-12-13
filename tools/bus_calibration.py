#!/usr/bin/env python3
"""Check the ares bus model against the MiSTer, and re-fit it when it drifts.

Why this exists.  Stock ares charges nothing for an SDRAM access and models no
cross-CPU contention, so it reads scene 4 at 7.52 fps against hardware's 4.93.
The fork's `--bus-model` fixes both, but it has two knobs that both make
everything slower -- a per-access cost and a contention strength -- and fitting
them one at a time produced a recipe that reproduced every RELATIVE arm delta
while doubling the absolute frame time.  Percent-of-park cancels absolute
error.  This compares TICKS.

Two checks, both against numbers measured on the MiSTer and recorded below:

  arms   the four contention-probe arms (DIAG_CONTENTION_PROBE).  The secondary
         either parks, hammers the FB port, or hammers SDRAM, while the primary
         renders and brackets its own passes.  This is what prices contention.
  frame  the whole frame, bucket by bucket, against an hw_read capture.  This
         is what prices DELIVERY -- the two disagree, and only this one answers
         "did the player get more frames".

  tools/bus_calibration.py arms
  tools/bus_calibration.py frame --scene 2
  tools/bus_calibration.py arms --bus-model bus=4,fb=4.4,queue=1,cost=0.8

The anchors are a measurement, not a constant: re-take them with `make hw-read`
after anything that changes what a frame does, and re-fit if they move.
"""
import argparse
import csv
import importlib.util
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARES_DEFAULT = Path.home() / 'src/ares-debug/build_audio/headless-ui/ares-headless'

# ---------------------------------------------------------------- the anchors
# MiSTer (mister.office.local), build-358, scene 4, bench pose, split pinned,
# pace bypassed.  Primary-half ticks per contention-probe arm.  park and the
# three deltas were read with the probe; the real arm was then confirmed within
# 0.02% by a direct hw_read of the same pose, so this is two measurements
# agreeing and not one reading.
ARM_HW = {'park': 22998, 'fb': 26103, 'sdram': 28149, 'real': 27206}
ARM_PROBE = {'park': 1, 'fb': 2, 'sdram': 3, 'real': 0}

# `make hw-read SCENE=n` medians, 2026-12-13, same rig and pose.  T includes
# the HUD; the player does not pay HU, so the frame period to compare against
# is T - HU, which is also what the HUD's own F field reports.
FRAME_HW = {
    4: {'T': 39005, 'H': 27212, 'S': 30411, 'HU': 2517, 'SW': 801, 'ID': 4318,
        'W': 23448, 'F': 5},
    2: {'T': 21435, 'H': 15324, 'S': 13927, 'HU': 2465, 'SW': 42, 'ID': 2,
        'W': 7964, 'F': 10},
}

# FRT is Phi/128 = 179,758 Hz; hw_read prints a tick as 5.563 us.
FRT_HZ = 179758.0

# (bucket, symbol, byte offset).  H + ID + HU + SW + L is the frame; S overlaps
# H (the other CPU's half) and W sits inside it.
BUCKETS = [('H',  '_prof_primary_half_ticks', 0),
           ('S',  '_shared', 32),                 # secondary_render_ticks
           ('ID', '_prof_primary_idle_ticks', 0),
           ('HU', '_prof_post_hud', 0),
           ('SW', '_prof_post_swap', 0),
           ('L',  '_prof_frame_logic', 0),
           ('W',  '_prof_pass_walls', 0)]
IN_FRAME = ('H', 'ID', 'HU', 'SW', 'L')


def baseline():
    """tools/baseline.py, which owns the single copy of the fitted recipe."""
    spec = importlib.util.spec_from_file_location(
        'baseline', ROOT / 'tools/baseline.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def symbols(lst, names):
    """Symbol -> address, tolerating the LTO .NN suffix GCC adds to statics."""
    want = {n: None for n in names}
    for line in Path(lst).read_text().splitlines():
        p = line.split()
        if len(p) >= 3:
            bare = re.sub(r'\.\d+$', '', p[2])
            if bare in want and want[bare] is None:
                want[bare] = int(p[0], 16)
    missing = sorted(n for n, v in want.items() if v is None)
    if missing:
        sys.exit(f'{lst}: symbols not found: {", ".join(missing)}')
    return want


def log_run(ares, rom, gf_addr, watches, frames, bus_model, out):
    """Run once, return [(display frame, game frame, [watch values])]."""
    cmd = [str(ares), '--frames', str(frames)]
    cmd += ['--bus-model', bus_model] if bus_model else ['--interpreter']
    # --gameframe reads a big-endian u16 and _frame_count is 32-bit, so point
    # it at the low half or every row reads zero.
    cmd += ['--gameframe', f'sdram:{gf_addr + 2:#x}', '--gameframe-log', str(out)]
    for addr in watches:
        cmd += ['--gameframe-watch', f'sdram:{addr:#x}:2']
    cmd += [str(rom)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not out.exists():
        sys.exit('ares-headless produced no log:\n'
                 + (proc.stderr or proc.stdout or '(no output)')[-800:])
    rows = []
    for r in csv.reader(open(out)):
        if not r or not r[0].isdigit():
            continue
        if len(r) < 2 + len(watches) or not all(c.strip() for c in r[2:]):
            continue
        rows.append((int(r[0]), int(r[1]),
                     [int(c, 16) for c in r[2:2 + len(watches)]]))
    # Boot leaves garbage in SDRAM, and one early row carried a game frame of
    # 17148 that alone would have set the frame rate.  Drop the first quarter.
    rows = [r for r in rows if r[0] >= frames // 4]
    if len(rows) < 10:
        sys.exit(f'{out}: only {len(rows)} usable rows')
    return rows


def arm_rom(bl, diag, rom_bytes, probe, out):
    """One probe arm.  Same binary, one DIAGCFG1 byte: layout noise alone moves
    these numbers 5-10%, so the arms must not be separate builds."""
    flags = dict(bl.HARNESS, GAMEPLAY_BENCH=4, FORCE_RES_MODE=1,
                 CONTENTION_PROBE=probe)
    out.write_bytes(bl.patch(rom_bytes, diag, flags))
    return out


def check_arms(args, bl, diag, rom_bytes, addrs):
    print(f'--- {args.bus_model or "model OFF"} ---')
    print(f'{"arm":<7}{"model":>8}{"MiSTer":>8}{"err":>8}'
          f'{"vs park":>9}{"want":>7}')
    park = None
    worst = 0.0
    for name, probe in ARM_PROBE.items():
        rom = arm_rom(bl, diag, rom_bytes, probe,
                      args.out / f'arm-{name}.32x')
        rows = log_run(args.ares, rom, addrs['_frame_count'],
                       [addrs['_prof_primary_half_ticks']], args.frames,
                       args.bus_model, args.out / f'arm-{name}.csv')
        half = statistics.mean(r[2][0] for r in rows[-args.window:])
        park = half if park is None else park
        err = 100 * (half - ARM_HW[name]) / ARM_HW[name]
        worst = max(worst, abs(err))
        print(f'{name:<7}{half:>8.0f}{ARM_HW[name]:>8}{err:>7.1f}%'
              f'{100 * (half - park) / park:>8.1f}%'
              f'{100 * (ARM_HW[name] - ARM_HW["park"]) / ARM_HW["park"]:>6.1f}%')
    print(f'worst absolute error {worst:.1f}%')
    return worst


def check_frame(args, bl, diag, rom_bytes, addrs):
    hw = FRAME_HW[args.scene]
    flags = dict(bl.HARNESS, GAMEPLAY_BENCH=args.scene)
    rom = args.out / f'frame-s{args.scene}.32x'
    rom.write_bytes(bl.patch(rom_bytes, diag, flags))
    cols = [b for b, _, _ in BUCKETS]
    print(f'scene {args.scene}, {args.frames / 60:.0f}s, '
          f'last {args.window} game frames')
    print(f'{"model":<34}{"fps":>6}' + ''.join(f'{c:>8}' for c in cols)
          + f'{"sum":>9}{"period":>9}')
    for name, bm in (('stock (interpreter)', None),
                     (args.bus_model, args.bus_model)):
        rows = log_run(args.ares, rom, addrs['_frame_count'],
                       [addrs[s] + o for _, s, o in BUCKETS], args.frames, bm,
                       args.out / f'frame-s{args.scene}-'
                                  f'{"stock" if not bm else "model"}.csv')
        per_gf = {gf: v for _, gf, v in rows}
        span = (rows[-1][0] - rows[0][0]) / 60.0
        fps = (rows[-1][1] - rows[0][1]) / span
        sel = [per_gf[g] for g in sorted(per_gf)[-args.window:]]
        means = [statistics.mean(c) for c in zip(*sel)]
        total = sum(m for (b, _, _), m in zip(BUCKETS, means) if b in IN_FRAME)
        print(f'{str(name)[:33]:<34}{fps:>6.2f}'
              + ''.join(f'{m:>8.0f}' for m in means)
              + f'{total:>9.0f}{FRT_HZ / fps:>9.0f}')
    # The HUD is on for an hw_read (it is what the counters are read from) and
    # off here, so compare against T - HU, which is what the HUD's F reports.
    period = hw['T'] - hw['HU']
    print(f'{"MiSTer (T - HU, HUD on)":<34}{FRT_HZ / period:>6.2f}'
          + ''.join(f'{hw.get(c, 0):>8}' if c in hw else f'{"-":>8}'
                    for c in cols)
          + f'{"-":>9}{period:>9}')


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('check', choices=('arms', 'frame'))
    ap.add_argument('--rom', type=Path, default=ROOT / 'rom/backrooms.32x')
    ap.add_argument('--lst', type=Path)
    ap.add_argument('--bus-model', default='hw',
                    help='a --bus-model spec, or "hw" for the fitted recipe '
                         '(baseline.HW_BUS_MODEL); default hw')
    ap.add_argument('--scene', type=int, default=4, choices=sorted(FRAME_HW),
                    help='frame check: a scene with a recorded hw_read')
    ap.add_argument('--frames', type=int, default=1500)
    ap.add_argument('--window', type=int, default=600,
                    help='game frames averaged at the end of the run')
    ap.add_argument('--out', type=Path, default=ROOT / 'rom/calibration')
    ap.add_argument('--ares', type=Path,
                    default=Path(os.environ.get('ARES_HEADLESS', ARES_DEFAULT)))
    args = ap.parse_args()
    bl = baseline()
    if args.bus_model.lower() == 'hw':
        args.bus_model = bl.HW_BUS_MODEL
    if not args.ares.exists():
        sys.exit(f'ares-headless not found at {args.ares}; pass --ares or set '
                 'ARES_HEADLESS')
    lst = args.lst or args.rom.with_suffix('.lst')
    if not lst.exists():
        sys.exit(f'{lst} not found; pass --lst')
    args.out.mkdir(parents=True, exist_ok=True)

    diag = bl.diag_indices()[0]
    addrs = symbols(lst, [s for _, s, _ in BUCKETS] + ['_frame_count'])
    rom_bytes = args.rom.read_bytes()
    if args.check == 'arms':
        check_arms(args, bl, diag, rom_bytes, addrs)
    else:
        check_frame(args, bl, diag, rom_bytes, addrs)


if __name__ == '__main__':
    main()
