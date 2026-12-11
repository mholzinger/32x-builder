#!/usr/bin/env python3
"""Recreate equal-layout ROMs and verify the archived native replay results."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from read_autoplay_capture import decode
from wall_emit_pipeline_ab import patch


def analyze(profile):
    directory=HERE/profile
    manifests={arm:json.loads((directory/(arm+'.manifest.json')).read_text()) for arm in 'ab'}
    trace=HERE/(profile+'-record-trace.json')
    with tempfile.TemporaryDirectory() as name:
        temp=Path(name)
        with ZipFile(HERE/'measurement-base.zip') as archive:
            base=archive.read('measurement-base.32x')
        rom=temp/'base.32x';rom.write_bytes(base)
        common=temp/'common.32x'
        subprocess.run([sys.executable,str(ROOT/'tools/autoplay_benchmark.py'),'make',str(rom),
                        '--mode','replay','--trace',str(trace),'--resolution','balanced',
                        '--adaptive-split','--paced','--solo','1','--wall-audio','2',
                        '--wall-timers-off','--output',str(common)],check=True,stdout=subprocess.DEVNULL)
        arms={arm:patch(common.read_bytes(),label)[0] for arm,label in [('a','reference'),('b','candidate')]}
    for arm,manifest in manifests.items():
        assert hashlib.sha256(base).hexdigest()==manifest['source_sha256']
        assert hashlib.sha256(trace.read_bytes()).hexdigest()==manifest['trace_sha256']
        assert hashlib.sha256(arms[arm]).hexdigest()==manifest['sha256']
    differences=[i for i,(a,b) in enumerate(zip(arms['a'],arms['b'])) if a!=b]
    assert len(differences)==6 and max(differences)-min(differences)==5
    assert manifests['a']['flags']==manifests['b']['flags']
    rows={}
    for path in sorted(directory.glob('*.png')):
        _,arm,take=path.stem.rsplit('-',2);take=int(take[1:])
        assert arm=='abba'[take] and take not in rows
        row=decode(path,manifests[arm]);bins=row['vblank_histogram']
        assert sum(bins.values())==120 and bins['16+']==0
        values=[i for i in range(1,16) for _ in range(bins[str(i)])]
        row.update(arm=arm,take=take,mean_delivered_vblanks=statistics.mean(values))
        rows[take]=row
    assert set(rows)==set(range(4)),'all four fresh loads are required'
    result=dict(profile=profile,host='mister.office.local',changed_rom_offsets=differences,
                captures=[rows[i] for i in range(4)])
    (directory/'verified-analysis.json').write_text(json.dumps(result,indent=2)+'\n')
    print(profile,{arm:[r['mean_delivered_vblanks'] for r in rows.values() if r['arm']==arm] for arm in 'ab'})


p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--profile',choices=['standing','crouch','all'],default='all')
a=p.parse_args()
for profile in ['standing','crouch'] if a.profile=='all' else [a.profile]:analyze(profile)
