# Elapsed-time-gated wall audio — 2026-11-18

Refines the unconditional checkpoint candidate `e397f91`, whose MiSTer record
shows zero dense-scene underruns but a genuine-crouch delivery regression.
`raycast_draw_walls` diagnostic mode2 checks the secondary's on-chip FRT between
complete quads, pumping only after8000 elapsed ticks (~44.5ms), then resetting
the interval after the pump. The primary passes0 and does not service audio.
Mode1 remains reproducible as the unconditional arm. `WALLPWM2` advertises mode2.

This is a refill opportunity inside long wall passes, not a hard real-time
scheduler or guarantee: one expensive quad or another long pass can still miss
a deadline. The tested buffer is the existing64ms default. The diagnostic16ms
buffer mode is not validated by this44.5ms threshold. Mixer arithmetic, PCM
buffers, sample cursors, decoder scheduling, geometry and resolution are unchanged.

Both A/B arms enable exact solo movement (byte32=1), retain ceiling divide and
quiet fill, and disable unsuccessful carpet stride (byte33=0). Only byte34
changes:0→2. Filenames ending`-1` designate the candidate arm, not mode1.
The existing authored-scene benchmark uses FULL, split160, pacing off, active
audio, frozen world clock, warm8/sample64. No ordinary defaults changed.

All eleven host checks pass. Five1,200-frame emulator pairs have identical
bank0 geometry rows70–223 and zero sampled underruns in both arms. Emulator
pass lengths differ greatly from hardware; these windows alone do not validate
the real refill deadline. Frozen emulator means follow (V100 is vblanks×100).

| Arm | G | R | V100 | W | L |
|---|---:|---:|---:|---:|---:|
| twaudio-crouch-crawl-0 | 1370 | 16236 | 700 | 2265 | 0 |
| twaudio-crouch-crawl-1 | 1370 | 16236 | 700 | 2265 | 0 |
| twaudio-walking-corridor-0 | 529 | 9425 | 500 | 4386 | 355 |
| twaudio-walking-corridor-1 | 529 | 9402 | 498 | 4386 | 355 |
| twaudio-walking-crawl-0 | 1656 | 17163 | 700 | 2265 | 0 |
| twaudio-walking-crawl-1 | 1656 | 17162 | 700 | 2265 | 0 |
| twaudio-walking-partitions-0 | 418 | 12691 | 600 | 5545 | 0 |
| twaudio-walking-partitions-1 | 418 | 12696 | 600 | 5545 | 0 |
| twaudio-walking-room-0 | 1946 | 9697 | 500 | 2295 | 0 |
| twaudio-walking-room-1 | 1946 | 9701 | 500 | 2295 | 0 |

Exact ROMs, symbols, SDRAM/DRAM dumps, source patch from`e397f91`, manifests,
raw per-frame distributions and verification JSON are archived under
`wall-audio-timed-2026-11-18/`. Generate pairs with:

```sh
python3 tools/gameplay_benchmark_ab.py ROM.32x --experiment wall-audio-timed   --with-solo-movement --motion --output-dir /tmp/timed-pairs
```

Use `--crouch --scene 3` for genuine crouched walking.
Native hardware runs are in progress; their complete findings follow separately.
The mode stays experimental until its measured tradeoffs and controls are complete.
