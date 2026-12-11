#!/usr/bin/env python3
"""Read native MiSTer autoplay completion captions and verify the recorded route."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image
from read_benchmark_digits import read


def decode(path, manifest):
    with Image.open(path) as image:
        if image.size != (320,224):
            raise ValueError('native 320x224 MiSTer capture required')
    if manifest['mode'] != 'replay' or manifest['expected_route_hash'] is None:
        raise ValueError('a replay ROM manifest is required for route verification')
    v=read(path,24,81,3);r=read(path,24,90,3);n,au,invalid=read(path,24,99,3)
    digest=read(path,24,108,1)[0]*100000+read(path,64,108,1)[0]
    if n!=manifest['steps']+manifest['skip_steps'] or digest!=manifest['expected_route_hash']:
        raise ValueError(f'REJECTED incomplete/divergent route: N={n}, hash={digest}')
    bins=[]
    for y in [144,153,162,171]:bins+=read(path,24,y,4)
    if not 0 < sum(bins) <= 128:
        raise ValueError('invalid rendered sample histogram')
    last=read(path,24,117,1)[0]
    seed=read(path,24,126,1)[0]*100000+read(path,64,126,1)[0]
    keys=['p50_nearest_rank','p95_nearest_rank','maximum']
    return dict(capture=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                rom_sha256=manifest['sha256'],route_verified=True,route_hash=digest,
                completed_steps=n,underruns=au,invalid_render_intervals=invalid,
                raw_render_ticks_valid=invalid==0,render_ticks=dict(zip(keys,r)),
                delivered_vblanks=dict(zip(keys,v)),
                vblank_histogram={str(i+1) if i<15 else '16+':x for i,x in enumerate(bins)},
                last_error_step=None if last==99999 else last,last_error_seed=seed)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('images',nargs='+',type=Path);p.add_argument('--manifest',required=True,type=Path)
    a=p.parse_args()
    try:
        manifest=json.loads(a.manifest.read_text())
        print(json.dumps([decode(path,manifest) for path in a.images],indent=2))
    except (ValueError,AssertionError,KeyError,OSError) as e:p.error(str(e))


if __name__=='__main__':main()
