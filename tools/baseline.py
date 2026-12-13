#!/usr/bin/env python3
"""Measure delivered frame rate per gameplay-bench scene.

Why this exists.  The per-pass tick counters (pass_walls, primary_half_ticks)
answer "did this pass get cheaper".  They do not answer "did the player get
more frames", because the frame is vblank-locked: shaving a pass buys nothing
until it removes a whole vblank.  This tool reads _frame_count, the engine's
own game-frame counter, over a fixed wall-clock window, so the answer is in
frames per second and not in ticks.

How it stays correct.  Two things in this repo move under benchmark tooling:
the diag_cfg index of a flag, and the SDRAM address of a counter.  Both are
derived here rather than hardcoded -- the indices come from the DIAG_* enum in
sh_src/diag_cfg.h, the addresses from the build's own .lst.  Adding a diag flag
or relinking the ROM needs no edit to this file.  (The older benchmark scripts
infer the config size from a chain of capability magics instead, which has to
grow a new magic for every flag and is currently one index behind.)

Both arms of a comparison are the same binary with one DIAGCFG1 byte patched,
because SH-2 code layout noise alone moves these numbers 5 to 10%.

Examples
--------
  tools/baseline.py rom/backrooms.32x
  tools/baseline.py rom/backrooms.32x --scene 4 --compare METRICS_AT_BOOT
  tools/baseline.py rom/backrooms.32x --set PEDGE_GATE_MASK=1 --json out.json
"""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SDRAM_BASE = 0x06000000
SDRAM_SIZE = 0x40000
ARES_DEFAULT = Path.home() / 'src/ares-debug/build_audio/headless-ui/ares-headless'

# The ares bus model fitted to the MiSTer: a per-access SDRAM cost (stock ares
# charges none, which alone is 32% optimistic) plus a queueing approximation of
# cross-CPU contention. `--bus-model hw` resolves to this; tools/bus_calibration.py
# re-checks it against the recorded hardware numbers and holds the anchors.
HW_BUS_MODEL = 'bus=3.5,fb=3.85,queue=1,epoch=4000,cost=0.78'

# Counters read out of SDRAM after the run.  _frame_count is the delivered
# game-frame counter and is 32-bit; the prof_* counters are 16-bit.
COUNTERS = {
    '_frame_count': 4,
    '_prof_dda_steps': 2,
    '_prof_pass_walls': 2,
    '_prof_primary_half_ticks': 2,
}

# Harness flags forced in every arm.  Without PIN_SPLIT the adaptive split
# controller moves the boundary between runs and no two numbers compare;
# without PACE_BYPASS the pacing governor hands back the same frame cadence
# however fast the render got, which hides the very thing being measured.
HARNESS = {'PIN_SPLIT': 1, 'BENCH_POSE': 1, 'PACE_BYPASS': 1,
           'METRICS_AT_BOOT': 0}


def diag_indices(header=ROOT / 'sh_src/diag_cfg.h'):
    """Map DIAG_* enum names (without the prefix) to their indices.

    Mirrors the C rules this header actually uses: an explicit `= N`, or one
    more than the previous member.  Comments are stripped first so a commented
    -out member cannot be picked up.
    """
    text = header.read_text()
    text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)
    text = re.sub(r'//[^\n]*', ' ', text)
    body = re.search(r'enum\s*\{(.*?)\}\s*;', text, flags=re.S)
    if not body:
        sys.exit(f'{header}: no DIAG_* enum found')
    out, nxt = {}, 0
    for member in body.group(1).split(','):
        m = re.match(r'\s*DIAG_(\w+)\s*(?:=\s*(\w+))?\s*$', member)
        if not m:
            continue
        nxt = int(m.group(2), 0) if m.group(2) else nxt
        out[m.group(1)] = nxt
        nxt += 1
    size = re.search(r'#define\s+DIAG_CFG_SIZE\s+(\d+)', text)
    if not size:
        sys.exit(f'{header}: no DIAG_CFG_SIZE')
    size = int(size.group(1))
    over = {k: v for k, v in out.items() if v >= size}
    if over:
        sys.exit('DIAG_CFG_SIZE is %d but these sit at or past it: %s'
                 % (size, ', '.join(f'{k}={v}' for k, v in sorted(over.items()))))
    return out, size


def sdram_offsets(lst, names):
    """Map symbol names to SDRAM offsets, tolerating an LTO .NN suffix.

    GCC renames file-static symbols (_frame_count -> _frame_count.33) and the
    number changes between builds, so match on the bare name.
    """
    want = {n: None for n in names}
    for line in lst.read_text().splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        bare = re.sub(r'\.\d+$', '', parts[2])
        if bare in want and want[bare] is None:
            addr = int(parts[0], 16)
            if not SDRAM_BASE <= addr < SDRAM_BASE + SDRAM_SIZE:
                sys.exit(f'{bare} at {addr:#x} is not in SDRAM; wrong .lst?')
            want[bare] = addr - SDRAM_BASE
    missing = sorted(n for n, v in want.items() if v is None)
    if missing:
        sys.exit(f'{lst.name}: symbols not found: {", ".join(missing)}')
    return want


def patch(rom_bytes, diag, overrides):
    """One arm: the same binary with DIAGCFG1 bytes set. Layout is untouched."""
    data = bytearray(rom_bytes)
    if data.count(b'DIAGCFG1') != 1:
        sys.exit('expected exactly one DIAGCFG1 block in the ROM')
    off = data.index(b'DIAGCFG1')
    for name, value in overrides.items():
        if name not in diag:
            sys.exit(f'unknown diag flag {name}; known: {", ".join(sorted(diag))}')
        if not 0 <= value <= 255:
            sys.exit(f'{name}={value} does not fit in a byte')
        data[off + diag[name]] = value
    return bytes(data)


def measure(ares, rom_path, offsets, frames, bus_model=None):
    lo = min(offsets.values())
    hi = max(off + COUNTERS[name] for name, off in offsets.items())
    dump = rom_path.with_suffix('.counters')
    if dump.exists():
        dump.unlink()
    cmd = [str(ares), '--frames', str(frames)]
    if bus_model:
        # Cross-CPU bus contention + the SDRAM access cost stock ares omits.
        # Without this every number here is ~32% optimistic against hardware.
        cmd += ['--bus-model', bus_model]
    cmd += ['--dump', f'32X SDRAM:{lo:#x}:{hi - lo}:{dump}', str(rom_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not dump.exists():
        sys.exit('ares-headless produced no dump:\n'
                 + (proc.stderr or proc.stdout or '(no output)')[-800:])
    blob = dump.read_bytes()

    def read(name):
        start = offsets[name] - lo
        width = COUNTERS[name]
        return struct.unpack('>I' if width == 4 else '>H',
                             blob[start:start + width])[0]

    return {name: read(name) for name in offsets}


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('rom', type=Path, help='the .32x to measure')
    ap.add_argument('--lst', type=Path,
                    help='symbol listing (default: the ROM with a .lst suffix)')
    ap.add_argument('--scene', type=int, action='append', metavar='N',
                    help='gameplay-bench scene, repeatable (default 1 2 4)')
    ap.add_argument('--frames', type=int, default=1800, metavar='N',
                    help='display frames per arm; 1800 = 30.0 s (default)')
    ap.add_argument('--set', action='append', default=[], metavar='FLAG=N',
                    help='force a diag flag in every arm, e.g. PEDGE_GATE_MASK=1')
    ap.add_argument('--compare', metavar='FLAG',
                    help='run each scene twice, with FLAG at 0 and at 1, '
                         'and report the frame-rate delta')
    ap.add_argument('--bus-model', dest='bus_model', default=None,
                    metavar='SPEC',
                    help='pass a --bus-model string to ares-headless; "hw" is '
                         f'the fitted recipe ({HW_BUS_MODEL}). Without it every '
                         'number here is optimistic: stock ares reads scene 4 '
                         'at 7.5 fps against hardware 4.9')
    ap.add_argument('--ares', type=Path,
                    default=Path(os.environ.get('ARES_HEADLESS', ARES_DEFAULT)),
                    help='ares-headless binary (or set ARES_HEADLESS)')
    ap.add_argument('--out', type=Path, help='directory for the patched ROMs')
    ap.add_argument('--json', type=Path, help='also write the results here')
    args = ap.parse_args()
    if args.bus_model and args.bus_model.lower() == 'hw':
        args.bus_model = HW_BUS_MODEL

    if not args.ares.exists():
        sys.exit(f'ares-headless not found at {args.ares}; pass --ares or set '
                 'ARES_HEADLESS')
    lst = args.lst or args.rom.with_suffix('.lst')
    if not lst.exists():
        sys.exit(f'{lst} not found; pass --lst')
    if args.frames < 60:
        sys.exit('--frames below 60 is a fraction of a second; too noisy to read')

    diag, _ = diag_indices()
    offsets = sdram_offsets(lst, COUNTERS)
    rom_bytes = args.rom.read_bytes()
    out = args.out or args.rom.parent / 'baseline'
    out.mkdir(parents=True, exist_ok=True)

    forced = dict(HARNESS)
    for item in args.set:
        name, _, value = item.partition('=')
        if not value:
            sys.exit(f'--set wants FLAG=N, got {item!r}')
        forced[name.removeprefix('DIAG_')] = int(value, 0)

    flag = args.compare.removeprefix('DIAG_') if args.compare else None
    if flag and flag not in diag:
        sys.exit(f'unknown diag flag {flag}; known: {", ".join(sorted(diag))}')
    arms = [0, 1] if flag else [None]
    seconds = args.frames / 60.0

    print(f'{args.rom.name}, {seconds:.1f} s per arm, '
          f'{"split pinned, pace bypassed" if HARNESS["PIN_SPLIT"] else "as built"}')
    header = f'{"scene":<6}'
    if flag:
        header += f'{flag + "=":<22}'
    print(header + f'{"fps":>7}{"frames":>8}{"dda":>7}'
                   f'{"pass_walls":>12}{"primary_half":>14}')

    results, previous = [], {}
    for scene in (args.scene or [1, 2, 4]):
        for arm in arms:
            overrides = dict(forced, GAMEPLAY_BENCH=scene)
            if flag:
                overrides[flag] = arm
            tag = f's{scene}' + (f'-{flag.lower()}{arm}' if flag else '')
            rom_path = out / f'{tag}.32x'
            rom_path.write_bytes(patch(rom_bytes, diag, overrides))
            value = measure(args.ares, rom_path, offsets, args.frames, args.bus_model)
            fps = value['_frame_count'] / seconds
            row = {'scene': scene, 'arm': arm, 'fps': round(fps, 2), **value}
            results.append(row)
            line = f'{scene:<6}'
            if flag:
                line += f'{arm:<22}'
            line += (f'{fps:>7.2f}{value["_frame_count"]:>8}'
                     f'{value["_prof_dda_steps"]:>7}'
                     f'{value["_prof_pass_walls"]:>12}'
                     f'{value["_prof_primary_half_ticks"]:>14}')
            if flag and arm == 1 and previous.get(scene):
                line += '   %+.1f%% fps' % (
                    100.0 * (value['_frame_count'] / previous[scene] - 1))
            print(line)
            previous[scene] = value['_frame_count']

    if args.json:
        args.json.write_text(json.dumps(
            {'rom': str(args.rom), 'frames': args.frames,
             'forced': forced, 'compare': flag, 'results': results}, indent=2))
        print(f'wrote {args.json}')


if __name__ == '__main__':
    main()
