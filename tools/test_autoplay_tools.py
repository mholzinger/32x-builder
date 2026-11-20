#!/usr/bin/env python3
"""Exercise replay generation, divergence refusal and native-caption verification."""
import copy
import json
import subprocess
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from read_benchmark_digits import glyph
from read_autoplay_capture import decode

ROOT=Path(__file__).resolve().parents[1]


class AutoplayTools(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def cli(self,*args):
        return subprocess.run([sys.executable,str(ROOT/'tools/autoplay_benchmark.py'),*map(str,args)],capture_output=True,text=True)

    def fixture(self):
        return dict(header=dict(version=4,frozen=1,pending=0,mode=2,completed=128,skip_steps=0,base_seed=33,maps=1,final_x=128,final_y=0,final_seed=33,final_pose=0,route_hash=1234567890,underruns=0,invalid_render=0),
                    records=[dict(step=i,seed=33,x=i,y=0,pad=4,angle=192,eye=128,resolution=0,phase=0) for i in range(128)],statistics={})

    def test_make_one_byte_pair_and_manifest(self):
        rom=bytearray(1000);rom[100:108]=b'DIAGCFG1';rom[200:208]=b'AUTOPAD1'
        source=self.root/'source.32x';source.write_bytes(rom)
        trace=self.root/'recording.json';trace.write_text(json.dumps(self.fixture()))
        outputs=[]
        for arm in [0,1]:
            output=self.root/f'arm{arm}.32x';outputs.append(output)
            result=self.cli('make',source,'--mode','replay','--trace',trace,'--solo',arm,'--output',output)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue(output.with_suffix('.manifest.json').exists())
        a,b=[p.read_bytes() for p in outputs]
        self.assertEqual([i for i,(x,y) in enumerate(zip(a,b)) if x!=y],[132])
        self.assertEqual(int.from_bytes(a[208:212],'big'),33)
        self.assertEqual(a[135],2)
        self.assertEqual(int.from_bytes(a[216:218],'big'),4)
        self.assertEqual(json.loads(trace.read_text()),self.fixture())

    def test_wall_probes_pair_changes_only_its_flag(self):
        rom=bytearray(1000)
        for offset,magic in [(100,b'DIAGCFG1'),(200,b'AUTOPAD1'),(600,b'PASSORD1'),(620,b'WALLPRF1')]:
            rom[offset:offset+8]=magic
        source=self.root/'source.32x';source.write_bytes(rom)
        trace=self.root/'recording.json';trace.write_text(json.dumps(self.fixture()))
        paths=[self.root/'on.32x',self.root/'off.32x']
        for path,flags in zip(paths,[[],['--wall-timers-off']]):
            result=self.cli('make',source,'--mode','replay','--trace',trace,'--output',path,*flags)
            self.assertEqual(result.returncode,0,result.stderr)
        a,b=[p.read_bytes() for p in paths]
        self.assertEqual([i for i,(x,y) in enumerate(zip(a,b)) if x!=y],[137])
        self.assertEqual(b[138:140],a[138:140])

    def test_quality_mismatch_refuses_replay(self):
        rom=bytearray(1000);rom[100:108]=b'DIAGCFG1';rom[200:208]=b'AUTOPAD1'
        source=self.root/'source.32x';source.write_bytes(rom)
        trace=self.root/'trace.json';trace.write_text(json.dumps(self.fixture()))
        result=self.cli('make',source,'--mode','replay','--trace',trace,'--resolution','balanced','--output',self.root/'out.32x')
        self.assertNotEqual(result.returncode,0)
        self.assertIn('effective resolution',result.stderr)

    def test_divergence_refuses_scores(self):
        a=self.fixture();b=copy.deepcopy(a);b['records'][37]['eye']=40
        paths=[self.root/'a.json',self.root/'b.json']
        for p,d in zip(paths,[a,b]):p.write_text(json.dumps(d))
        result=self.cli('compare',*paths)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('step 37, eye',result.stderr)
        self.assertNotIn('route_verified',result.stdout)

    def test_final_endpoint_refuses_scores(self):
        a=self.fixture();b=copy.deepcopy(a);b['header']['final_x']+=1
        paths=[self.root/'a.json',self.root/'b.json']
        for p,d in zip(paths,[a,b]):p.write_text(json.dumps(d))
        result=self.cli('compare',*paths)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('final_x',result.stderr)
        self.assertNotIn('route_verified',result.stdout)

    def test_soak_excludes_oldest_during_unpublished_overwrite(self):
        data=bytearray(262144);digest=2166136261
        for i in range(129):
            raw=bytearray(struct.pack('>Iii6H4BI',33,i,0,4,100,3,20,30,0,192,128,0,128,0))
            for byte in raw[:14]+raw[24:27]+bytes([0]):digest=((digest^byte)*16777619)&0xffffffff
            struct.pack_into('>I',raw,28,digest)
            off=512+(i%128)*32;data[off:off+32]=raw
        # Simulate opening step129: oldest slot already overwritten, pending not yet visible.
        data[544:576]=bytes(32)
        struct.pack_into('>20I',data,256,4,3,129,digest,1,0,0,33,128,0,0,1,0,0xffffffff,0,0,0,0,0,0)
        ram=self.root/'run.ram';ram.write_bytes(data)
        symbols=self.root/'run.lst';symbols.write_text('06000100 B _autoplay_header\n06000200 B _pace_ring\n')
        output=self.root/'trace.json'
        result=self.cli('read','--symbols',symbols,'--sdram',ram,'--output',output)
        self.assertEqual(result.returncode,0,result.stderr)
        records=json.loads(output.read_text())['records']
        self.assertEqual(len(records),127);self.assertEqual(records[0]['step'],2)

    def test_native_caption_hash_and_histogram(self):
        image=Image.new('RGB',(320,224))
        def digits(x,y,value,width=5):
            for k,c in enumerate(f'{value:0{width}d}'):
                for dy,row in enumerate(glyph[c]):
                    for dx in range(8):
                        if row&(128>>dx):image.putpixel((x+k*8+dx,y+dy),(255,255,255))
        for y,values in [(81,[4,5,6]),(90,[10000,15000,20000]),(99,[128,0,0])]:
            for k,v in enumerate(values):digits(24+k*64,y,v)
        digits(24,108,1234567890,10);digits(24,117,99999);digits(24,126,0,10)
        for i in range(16):digits(24+(i%4)*64,144+(i//4)*9,120 if i==3 else 0)
        path=self.root/'native-fixture.png';image.save(path)
        manifest=dict(mode='replay',expected_route_hash=1234567890,steps=128,skip_steps=0,sha256='fixture')
        data=decode(path,manifest)
        self.assertTrue(data['route_verified']);self.assertEqual(data['vblank_histogram']['4'],120)
        manifest['expected_route_hash']+=1
        with self.assertRaisesRegex(ValueError,'REJECTED'):decode(path,manifest)


if __name__=='__main__':unittest.main()
