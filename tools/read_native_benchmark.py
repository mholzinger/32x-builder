#!/usr/bin/env python3
"""Decode native MiSTer fixed-scene captions; reject any non-exact font match.

The floor and underrun fields are live HUD snapshots, NOT frozen averages.
The geometry hash covers only rows 70..183, excluding benchmark and MD text.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image
from read_benchmark_digits import read


def decode(path):
    image = Image.open(path).convert('RGB')
    if image.size != (320, 224):
        raise ValueError(f'{path}: native 320x224 capture required')
    grid, render, v100 = read(path, 24, 41, 3)
    wall, lut = read(path, 24, 50, 2)
    return {
        'capture': path.name,
        'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'frozen_64_frame_means': dict(G=grid, R=render, V100=v100, W=wall, L=lut),
        'live_carpet_ticks': read(path, 144, 208, 1, md=True)[0],
        'live_audio_underruns': read(path, 168, 184, 1, md=True)[0],
        'geometry_rows_70_183_sha256': hashlib.sha256(
            image.crop((0, 70, 320, 184)).tobytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images', nargs='+', type=Path)
    args = parser.parse_args()
    print(json.dumps([decode(path) for path in args.images], indent=2))


if __name__ == '__main__':
    main()
