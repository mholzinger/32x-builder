#!/usr/bin/env python3
"""Reorder the wall kernel's final ADD/DT/BF at identical addresses.

No source-layout comparison: both arms have the same size and differ only in
three existing instruction words. Recognize and verify the complete four-pixel
kernel, including its branch target, before touching anything.
"""
import argparse
import hashlib
import json
from pathlib import Path


def kernels(data):
    found=[]
    for start in range(0,len(data)-60,2):
        pixel=data[start:start+14]
        words=[int.from_bytes(pixel[i:i+2],'big') for i in range(0,14,2)]
        if (words[0]&0xff0f)!=0x6003 or words[1]!=0x4029:
            continue
        if (words[2]&0xff0f)!=0x2009 or (words[3]&0xff0f)!=0x010c:
            continue
        if (words[4]&0xf00f)!=0x300c or (words[5]&0xf0ff)!=0x2010 or (words[6]&0xf00f)!=0x300c:
            continue
        if data[start:start+42]!=pixel*3 or data[start+42:start+54]!=pixel[:12]:
            continue
        tail=[int.from_bytes(data[i:i+2],'big') for i in range(start+54,start+60,2)]
        if tail[0]==words[6] and (tail[1]&0xf0ff)==0x4010 and tail[2]==0x8be1:
            found.append((start,'reference',words[6],tail[1]))
        if (tail[0]&0xf0ff)==0x4010 and tail[1]==0x8fe2 and tail[2]==words[6]:
            found.append((start,'candidate',words[6],tail[0]))
    return found


def patch(data,arm):
    found=kernels(data)
    if len(found)!=1:
        raise ValueError(f'expected exactly one verified four-pixel kernel, found {len(found)}')
    start,original,add,dt=found[0]
    out=bytearray(data)
    words=[add,dt,0x8be1] if arm=='reference' else [dt,0x8fe2,add]
    out[start+54:start+60]=b''.join(w.to_bytes(2,'big') for w in words)
    assert kernels(out)==[(start,arm,add,dt)]
    assert len(out)==len(data)
    return bytes(out),dict(kernel_offset=start,patch_offset=start+54,original_arm=original,arm=arm,
                          before=data[start+54:start+60].hex(),after=out[start+54:start+60].hex())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rom',type=Path);p.add_argument('--arm',choices=['reference','candidate'],required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.resolve()==a.rom.resolve():p.error('refusing to overwrite the source ROM')
    try:
        source=a.rom.read_bytes();out,metadata=patch(source,a.arm)
    except (ValueError,OSError) as e:p.error(str(e))
    a.output.write_bytes(out)
    metadata.update(source_sha256=hashlib.sha256(source).hexdigest(),sha256=hashlib.sha256(out).hexdigest())
    a.output.with_suffix('.pipeline.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(json.dumps(metadata,indent=2))


if __name__=='__main__':main()
