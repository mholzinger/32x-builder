#!/usr/bin/env python3
"""Reproduce the home-MiSTer analysis; reject mixed routes or incomparable arms."""
import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from read_autoplay_capture import decode


def distribution(row):
    bins=row['vblank_histogram'];n=sum(bins.values())
    assert n==EXPECTED_SAMPLES,(row['capture'],n,EXPECTED_SAMPLES)
    if bins['16+']:
        return dict(samples=n,mean=None,median=None,tail_censored=True)
    values=[v for v in range(1,16) for _ in range(bins[str(v)])]
    assert row['delivered_vblanks']['p50_nearest_rank']==values[math.ceil(n*.5)-1]
    assert row['delivered_vblanks']['p95_nearest_rank']==values[math.ceil(n*.95)-1]
    assert row['delivered_vblanks']['maximum']==max(values)
    return dict(samples=n,mean=statistics.mean(values),median=statistics.median(values),tail_censored=False)


parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group();group.add_argument('--later',action='store_true');group.add_argument('--crouch',action='store_true');args=parser.parse_args()
variant='later' if args.later else 'crouch' if args.crouch else None
prefix='autoplay-'+variant if variant else 'autoplay-bench'
manifests={arm:json.loads(((HERE/(variant+'-'+arm+'.manifest.json')) if variant else (HERE.parent/(arm+'.manifest.json'))).read_text()) for arm in 'abc'}
trace_path=HERE/'crouch-record-trace.json' if args.crouch else HERE.parent/('later-record-trace.json' if args.later else 'record-trace.json')
trace=json.loads(trace_path.read_text())
EXPECTED_SAMPLES=sum(r['rendered'] and r['step']>=8 for r in trace['records'])
for m in manifests.values():
    assert hashlib.sha256(trace_path.read_bytes()).hexdigest()==m['trace_sha256']
    assert m['expected_route_hash']==trace['header']['route_hash']
with ZipFile(HERE/(variant+'-inputs.zip') if variant else HERE.parent/'hardware-bundle.zip') as archive:
    roms={a:archive.read('roms/'+prefix+'-'+a+'.32x') for a in 'abc'}
for a,m in manifests.items():assert hashlib.sha256(roms[a]).hexdigest()==m['sha256']
for a,b,flag in [('a','b',32),('b','c',34)]:
    for field in ['source_sha256','seed','steps','skip_steps','trace_sha256','expected_route_hash']:
        assert manifests[a][field]==manifests[b][field],field
    x,y=roms[a],roms[b]
    assert len(x)==len(y)
    assert [i for i,(v,w) in enumerate(zip(x,y)) if v!=w]==[x.index(b'DIAGCFG1')+flag]
expected={0:'b',1:'c',2:'c',3:'b'} if variant else {0:'a',1:'b',2:'b',3:'a',4:'b',5:'c',6:'c',7:'b'}
rows={}
for path in sorted(HERE.glob('*-'+prefix+'-*-t?.png')):
    _,arm,take=path.stem.rsplit('-',2);take=int(take[1:])
    assert expected[take]==arm and take not in rows,path.name
    row=decode(path,manifests[arm]);row.update(arm=arm,take=take)
    row['distribution']=distribution(row)
    with Image.open(path) as image:
        rgb=image.convert('RGB')
        pixels=b''.join(rgb.crop(box).tobytes() for box in [(0,0,320,72),(0,180,320,224),(0,72,8,180),(280,72,320,180)])
        row['outside_summary_rgb_sha256']=hashlib.sha256(pixels).hexdigest()
    rows[take]=row
assert set(rows)==set(expected),('missing captures',set(expected)-set(rows))
experiments={}
for name,baseline,candidate in ([('timed-'+variant,[0,3],[1,2])] if variant else [('solo',[0,3],[1,2]),('timed',[4,7],[5,6])]):
    def arm(ids):
        selected=[rows[i] for i in ids]
        means=[r['distribution']['mean'] for r in selected]
        return dict(takes=ids,mean_vblanks_by_run=means,
                    p95_vblanks_by_run=[r['delivered_vblanks']['p95_nearest_rank'] for r in selected],
                    max_vblanks_by_run=[r['delivered_vblanks']['maximum'] for r in selected],
                    underruns_by_run=[r['underruns'] for r in selected],
                    render_raw_valid=all(r['raw_render_ticks_valid'] for r in selected))
    experiments[name]=dict(baseline=arm(baseline),candidate=arm(candidate))
output=dict(host='mister.office.local' if args.later else 'mister.tv.local',route_verified=True,expected_route_hash=trace['header']['route_hash'],
            samples_per_capture=EXPECTED_SAMPLES,experiments=experiments,captures=[rows[i] for i in sorted(expected)],
            outside_summary_rgb_identical=len({r['outside_summary_rgb_sha256'] for r in rows.values()})==1)
(HERE/('results-'+variant+'.json' if variant else 'results.json')).write_text(json.dumps(output,indent=2)+'\n')
print(json.dumps(experiments,indent=2))
