#!/usr/bin/env python3
"""Read named profiler globals from a complete big-endian 32X SDRAM dump.

Example dump: ares-headless --frames 600 --dump sdram:0:262144:ram.bin ROM
Always use the .lst from that exact build. Adjacent names need not be adjacent
addresses: walls, carpet, ceiling are three separate uint16 counters.
"""
import argparse,json,re,struct
from pathlib import Path
DEFAULTS=['prof_pass_clear','prof_pass_ceil','prof_pass_carpet','prof_pass_walls','prof_pass_slab','prof_pass_ovl','prof_pass_sprite','prof_pass_lights','prof_primary_idle_ticks','prof_primary_half_ticks','prof_wall_lut_ticks','prof_pace_hold','prof_fill_ticks']
def load_symbols(path):
    symbols={}
    for line in path.read_text().splitlines():
        m=re.fullmatch(r'([0-9a-fA-F]+)\s+\w\s+_(\S+)',line.strip())
        if m:symbols[m[2]]=int(m[1],16)
    return symbols

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--symbols',required=True,type=Path);p.add_argument('--sdram',required=True,type=Path)
    p.add_argument('--counter',action='append',help='symbol:width, where width is 2 or 4 bytes; overrides defaults')
    a=p.parse_args();symbols=load_symbols(a.symbols)
    data=a.sdram.read_bytes()
    if len(data)!=262144:p.error('expected a complete 262144-byte SDRAM dump')
    fields=a.counter or [f'{name}:2' for name in DEFAULTS];out={}
    for field in fields:
     try:name,width=field.rsplit(':',1);width=int(width)
     except ValueError:p.error(f'invalid counter: {field}')
     name=name.removeprefix('_')
     if width not in [2,4]:p.error('counter width must be 2 or 4')
     if name not in symbols:p.error(f'missing symbol: {name}')
     address=symbols[name];offset=address-0x06000000
     if not 0<=offset<=len(data)-width:p.error(f'not in SDRAM: {name} at {address:#x}')
     out[name]=dict(address=f'0x{address:08x}',bytes=width,value=struct.unpack_from('>H' if width==2 else '>I',data,offset)[0])
    print(json.dumps(dict(symbols=str(a.symbols),sdram=str(a.sdram),counters=out),indent=2))

if __name__=="__main__":main()
