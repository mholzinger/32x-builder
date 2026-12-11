#!/usr/bin/env python3
"""Build, decode and compare deterministic real-game autoplay benchmarks."""
import argparse
import collections
import hashlib
import json
import math
import statistics
import struct
from pathlib import Path
from read_benchmark_memory import load_symbols

N = 128
ROUTE = ('seed', 'x', 'y', 'pad', 'angle', 'eye', 'resolution', 'phase')


def distribution(values):
    if not values:
        return None
    ordered = sorted(values)
    return dict(count=len(values), mean=statistics.mean(values),
                median=statistics.median(values),
                p95=ordered[math.ceil(len(values)*.95)-1], maximum=ordered[-1],
                histogram=dict(sorted(collections.Counter(values).items())))


def stats(records):
    sampled = [r for r in records if r['step'] >= 8]
    rendered = [r for r in sampled if r['rendered']]
    return dict(warmup_steps=8, rendered_steps=len(rendered),
                render_ticks=distribution([r['render_ticks'] for r in rendered if not r['invalid_render']]),
                delivered_vblanks=distribution([r['vblanks'] for r in rendered]),
                all_step_vblanks=distribution([r['vblanks'] for r in sampled]),
                transition_steps=[r['step'] for r in sampled if not r['rendered']],
                vblank_changes=sum(a['vblanks'] != b['vblanks'] for a,b in zip(rendered,rendered[1:])),
                worst_steps=[{k:r[k] for k in ('step','seed','x','y','angle','eye','pad','phase','vblanks','render_ticks','wall_ticks','carpet_ticks','invalid_render')} for r in sorted(sampled,key=lambda r:r['vblanks'],reverse=True)[:10]])


def make(args):
    data = bytearray(args.rom.read_bytes())
    if data.count(b'DIAGCFG1') != 1 or data.count(b'AUTOPAD1') != 1:
        raise ValueError('requires exactly one DIAGCFG1 and AUTOPAD1 capability')
    cfg = data.index(b'DIAGCFG1'); table = data.index(b'AUTOPAD1')
    if cfg+(38 if b'WALLPRF1' in data else 37 if b'PASSORD1' in data else 36) > len(data) or table+272 > len(data):
        raise ValueError('truncated diagnostic/replay block')
    mode = {'record':1, 'replay':2, 'soak':3}[args.mode]
    seed = args.seed
    skip = args.skip
    trace = None
    if args.mode == 'replay':
        if args.trace is None:
            raise ValueError('replay requires --trace from a completed record run')
        trace = json.loads(args.trace.read_text())
        h=trace['header']
        if h.get('version')!=4 or h.get('mode') not in (1,2) or not h.get('frozen') or h.get('pending'):
            raise ValueError('replay requires a frozen schema-4 recording/replay')
        skip = trace['header']['skip_steps']
        if trace['header']['completed'] != skip+N or len(trace['records']) != N:
            raise ValueError('replay requires the complete 128-step recording')
        if [r['step'] for r in trace['records']] != list(range(skip,skip+N)):
            raise ValueError('recording steps must cover the specified window')
        seed = trace['header']['base_seed']
        target_resolution=7 if args.resolution=='balanced' else 0
        if any(r['resolution']!=target_resolution for r in trace['records']):
            raise ValueError('recorded effective resolution differs from requested replay quality')
        for i,r in enumerate(trace['records']):
            if not 0 <= r['pad'] <= 0xfff:
                raise ValueError('invalid replay joypad bits')
            struct.pack_into('>H', data, table+16+i*2, r['pad'])
    if seed is None:
        seed = 0x1234567
    if not 0 <= seed <= 0xffffffff:
        raise ValueError('seed must fit uint32')
    if not 0 <= skip <= 65535:
        raise ValueError('skip must fit uint16')
    config_size=38 if b'WALLPRF1' in data else 37 if b'PASSORD1' in data else 36
    if args.pass_order and config_size<37:raise ValueError('pass order requires PASSORD1 capability')
    data[cfg+8:cfg+config_size] = bytes(config_size-8)
    flags = {9:0 if args.adaptive_split else 1, 13:8 if args.resolution=='balanced' else 1, 18:0 if args.paced else 1, 28:1, 30:1, 32:args.solo, 34:args.wall_audio, 35:mode}
    if config_size>36:flags[36]=args.pass_order
    if args.wall_timers_off and config_size<38:raise ValueError('wall timer gate requires WALLPRF1 capability')
    if config_size>37:flags[37]=int(args.wall_timers_off)
    for k,v in flags.items(): data[cfg+k] = v
    struct.pack_into('>IHH', data, table+8, seed, N, skip)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    manifest = dict(source_sha256=hashlib.sha256(args.rom.read_bytes()).hexdigest(),
                    sha256=hashlib.sha256(data).hexdigest(), mode=args.mode, seed=seed,
                    steps=N, skip_steps=skip, flags=flags, policy=f'{args.resolution}; split={"adaptive" if args.adaptive_split else "160"}; pacing={"on" if args.paced else "off"}; metrics off; audio on',
                    expected_route_hash=trace['header']['route_hash'] if trace else None,
                    trace_sha256=hashlib.sha256(args.trace.read_bytes()).hexdigest() if trace else None)
    args.output.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))


def read(args):
    symbols = load_symbols(args.symbols); data = args.sdram.read_bytes()
    if len(data) != 262144:
        raise ValueError('complete 262144-byte SDRAM dump required')
    def offset(name, size):
        off = symbols[name]-0x06000000
        if not 0 <= off <= len(data)-size:
            raise ValueError('invalid symbol range: '+name)
        return off
    h = struct.unpack_from('>20I',data,offset('autoplay_header',80))
    if h[0] != 4 or h[1] not in (1,2,3) or h[8] != N or not h[11]:
        raise ValueError('uninitialized/unsupported autoplay capture')
    if h[1] != 3 and (h[2] != h[12]+N or h[6] or not h[19]):
        raise ValueError('record/replay has not frozen 128 complete steps; run more frames')
    start = max(0,h[2]-N+(1 if h[1]==3 and h[2]>=N else 0))
    base = offset('pace_ring',4096); records=[]; previous=None
    for i in range(start,h[2]):
        raw = bytearray(data[base+(i%N)*32:base+(i%N+1)*32])
        values = struct.unpack('>Iii6H4BI',raw)
        keys = ['seed','x','y','pad','render_ticks','vblanks','wall_ticks','carpet_ticks','underruns','angle','eye','resolution','flags','route_hash']
        r = dict(zip(keys,values));r['step']=i;r['phase']=r['flags']&15
        r['rendered']=bool(r['flags']&128);r['invalid_render']=bool(r['flags']&64)
        raw[27] &= 15
        if i==0: previous=2166136261
        if previous is not None:
            digest=previous
            for b in raw[:14]+raw[24:28]: digest=((digest^b)*16777619)&0xffffffff
            if digest != r['route_hash']:
                raise ValueError(f'corrupt route hash at step {i}; use exact symbols')
        previous=r['route_hash'];records.append(r)
    digest=records[-1]['route_hash'] if records else h[3]
    if h[1]!=3:
        for word in h[15:19]:
            for byte in struct.pack('>I',word):digest=((digest^byte)*16777619)&0xffffffff
    if records and digest != h[3]:
        raise ValueError('header/trace publication mismatch')
    header=dict(zip(['version','mode','completed','route_hash','maps','invalid_render','pending','base_seed','capacity','underruns','last_au','started','skip_steps','last_error_step','last_error_seed','final_x','final_y','final_seed','final_pose','frozen'],h))
    result=dict(header=header,records=records,statistics=stats(records))
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(header=header,statistics=result['statistics']),indent=2))


def compare(args):
    a,b=[json.loads(p.read_text()) for p in [args.baseline,args.candidate]]
    if any(d['header'].get('version')!=4 or not d['header'].get('frozen') or d['header'].get('pending') for d in (a,b)):
        raise ValueError('comparison requires frozen schema-4 traces')
    if a['header']['mode']!=2 or b['header']['mode']!=2:
        raise ValueError('scoring requires two replay runs, not exploratory autoplay')
    if a['header']['completed']!=a['header']['skip_steps']+N or b['header']['completed']!=b['header']['skip_steps']+N:
        raise ValueError('incomplete replay')
    for key in ('base_seed','skip_steps'):
        if a['header'][key]!=b['header'][key]:raise ValueError('route metadata differs: '+key)
    if len(a['records'])!=N or len(b['records'])!=N:raise ValueError('incomplete route records')
    for i,(x,y) in enumerate(zip(a['records'],b['records'])):
        for key in ('step',)+ROUTE:
            if x[key]!=y[key]:raise ValueError(f'REJECTED route divergence step {i}, {key}: {x[key]} != {y[key]}')
    for key in ('final_x','final_y','final_seed','final_pose','maps','route_hash'):
        if a['header'][key]!=b['header'][key]:raise ValueError('REJECTED route endpoint/history differs: '+key)
    print(json.dumps(dict(route_verified=True,raw_render_comparable=all(not r['invalid_render'] for d in (a,b) for r in d['records'] if r['rendered'] and r['step']>=8),steps=N,route_hash=a['header']['route_hash'],
                         baseline=a['statistics'],candidate=b['statistics'],
                         underruns=[a['header']['underruns'],b['header']['underruns']],
                         invalid_render=[a['header']['invalid_render'],b['header']['invalid_render']]),indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    m=sub.add_parser('make');m.add_argument('rom',type=Path);m.add_argument('--mode',choices=['record','replay','soak'],required=True);m.add_argument('--trace',type=Path);m.add_argument('--seed',type=lambda s:int(s,0));m.add_argument('--skip',type=int,default=0);m.add_argument('--resolution',choices=['full','balanced'],default='full');m.add_argument('--adaptive-split',action='store_true');m.add_argument('--paced',action='store_true');m.add_argument('--wall-timers-off',action='store_true');m.add_argument('--pass-order',type=int,choices=[0,1],default=0);m.add_argument('--solo',type=int,choices=[0,1],default=0);m.add_argument('--wall-audio',type=int,choices=[0,1,2],default=0);m.add_argument('--output',type=Path,required=True);m.set_defaults(func=make)
    r=sub.add_parser('read');r.add_argument('--symbols',type=Path,required=True);r.add_argument('--sdram',type=Path,required=True);r.add_argument('--output',type=Path,required=True);r.set_defaults(func=read)
    c=sub.add_parser('compare');c.add_argument('baseline',type=Path);c.add_argument('candidate',type=Path);c.set_defaults(func=compare)
    a=p.parse_args()
    try:a.func(a)
    except (ValueError,KeyError,OSError) as e:p.error(str(e))


if __name__=='__main__':main()
