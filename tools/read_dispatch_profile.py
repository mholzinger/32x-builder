#!/usr/bin/env python3
"""Read frozen fixed-scene means and censor-aware primary-clock dispatch data."""
import argparse,json,struct
from pathlib import Path
from read_benchmark_memory import load_symbols
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--symbols',type=Path,required=True);p.add_argument('--sdram',type=Path,required=True);a=p.parse_args()
b=a.sdram.read_bytes();symbols=load_symbols(a.symbols)
if len(b)!=262144:p.error('complete 262144-byte SDRAM dump required')
def read(name,fmt):
 if name not in symbols:p.error(f'missing {name}')
 off=symbols[name]-0x06000000;length=struct.calcsize(fmt)
 if not 0<=off<=len(b)-length:p.error(f'invalid SDRAM range: {name}')
 return struct.unpack_from(fmt,b,off)
version=read('prof_dispatch_version','>I')[0]
if version not in [1,2]:p.error('unsupported/uninitialized dispatch schema')
values=read('prof_benchmark_values','>8I')
if values[6]!=64 or not values[7]:p.error('benchmark has not finished 64 samples; run more frames')
raw=read('prof_dispatch_stats','>36I');fields=['calls','waited','censored','invalid','observation_sum','wait_sum','nonwork_sum','observation_max','wait_max','nonwork_max'];phases={}
for n,name in enumerate(['half','tail']):
 data=raw[n*18:(n+1)*18];row=dict(zip(fields,data));row['nonwork_histogram']=data[10:]
 if row['calls']!=64 or row['waited']+row['censored']!=64:p.error(f'incomplete phase window: {name}')
 if sum(row['nonwork_histogram'])!=row['waited']-row['invalid']:p.error(f'inconsistent histogram: {name}')
 valid=row['waited']-row['invalid'];row['mean_nonwork_when_blocked']=row['nonwork_sum']/valid if valid else None
 row['mean_wait_when_blocked']=row['wait_sum']/row['waited'] if row['waited'] else None;phases[name]=row
result=dict(symbols=str(a.symbols),sdram=str(a.sdram),schema=version,benchmark=dict(zip(['G','R','V100','W','L','C','samples','scene'],values)),phases=phases)
if version>=2:
 render=list(read('prof_bench_render_samples','>64H'));vblanks=list(read('prof_bench_vblank_samples','>64H'))
 if (sum(render)+32)//64!=values[1] or (sum(vblanks)*100+32)//64!=values[2]:p.error('sample arrays disagree with frozen means')
 def distribution(samples):
  s=sorted(samples)
  return dict(median=(s[31]+s[32])/2,p95_nearest_rank=s[60],maximum=s[-1])
 result['render_distribution']=distribution(render);result['vblank_distribution']=distribution(vblanks)
 result['render_samples']=render;result['vblank_samples']=vblanks
print(json.dumps(result,indent=2))
