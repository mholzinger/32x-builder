# Elapsed-time-gated wall audio — 2026-11-18

Refines the unconditional checkpoint candidate `e397f91`, whose MiSTer record
shows zero dense-scene underruns but a genuine-crouch delivery regression.
`raycast_draw_walls` diagnostic mode 2 checks the secondary's on-chip FRT between
complete quads, pumping only after 8000 elapsed ticks (~44.5 ms), then resetting
the interval after the pump. The primary passes 0 and does not service audio.
Mode 1 remains reproducible as the unconditional arm. `WALLPWM2` advertises mode 2.

This is a refill opportunity inside long wall passes, not a hard real-time
scheduler or guarantee: one expensive quad or another long pass can still miss
a deadline. The tested buffer is the existing 64 ms default. The diagnostic 16 ms
buffer mode is not validated by this 44.5 ms threshold. Mixer arithmetic, PCM
buffers, sample cursors, decoder scheduling, geometry and resolution are unchanged.

Both A/B arms enable exact solo movement (byte 32=1), retain ceiling divide and
quiet fill, and disable unsuccessful carpet stride (byte 33=0). Only byte 34
changes:0→2. Filenames ending`-1` designate the candidate arm, not mode 1.
The existing authored-scene benchmark uses FULL, split 160, pacing off, active
audio, frozen world clock, warm 8/sample 64. No ordinary defaults changed.

All eleven host checks pass. Five 1,200-frame emulator pairs have identical
bank 0 geometry rows 70–223 and zero sampled underruns in both arms. Emulator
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
Completed native hardware findings follow below. Source defaults remain OFF;
a separately patched normal-gameplay test ROM enables mode 2 and solo mixing.

## Complete MiSTer A–B–B–A validation

Fresh loads, 28-second settle, four scenes, exact-font native PNG decoding.
Means use the existing 64-frame window; AU is cumulative at capture. The
crouch fixture is eye 64, whereas ordinary fully crouched gameplay targets 40;
this is a crouched fixed-pose test, not a free-walking/full-crouch soak.

| Scene | Arm/take | G | R | V | W | L | AU |
|---|---|---:|---:|---:|---:|---:|---:|
| crawl | 0-t 0 | 1810 | 26470 | 10.88 | 7318 | 0 | 0 |
| crawl | 1-t 1 | 1810 | 26513 | 10.91 | 7279 | 0 | 0 |
| crawl | 1-t 2 | 1810 | 26534 | 10.97 | 7276 | 0 | 0 |
| crawl | 0-t 3 | 1809 | 26470 | 10.86 | 7316 | 0 | 0 |
| partitions | 0-t 0 | 713 | 36290 | 14.00 | 23230 | 0 | 130 |
| partitions | 1-t 1 | 713 | 36502 | 14.00 | 22985 | 0 | 0 |
| partitions | 1-t 2 | 713 | 36506 | 14.00 | 22989 | 0 | 0 |
| partitions | 0-t 3 | 713 | 36286 | 14.00 | 23228 | 0 | 129 |
| corridor | 0-t 0 | 771 | 20495 | 8.36 | 12255 | 733 | 0 |
| corridor | 1-t 1 | 771 | 20304 | 8.36 | 12008 | 723 | 0 |
| corridor | 1-t 2 | 770 | 20309 | 8.36 | 12012 | 724 | 0 |
| corridor | 0-t 3 | 770 | 20502 | 8.36 | 12256 | 734 | 0 |
| room | 0-t 0 | 2501 | 18514 | 8.00 | 7438 | 0 | 0 |
| room | 1-t 1 | 2502 | 18519 | 8.00 | 7437 | 0 | 0 |
| room | 1-t 2 | 2501 | 18517 | 8.00 | 7440 | 0 | 0 |
| room | 0-t 3 | 2498 | 18517 | 8.00 | 7442 | 0 | 0 |

Dense partition audio recovers: AU130/129→0/0, with delivery 14.00 in every run.
R rises 36290/36286→36502/36506: a small cost, not a renderer speedup. Crouch
V is 10.88/10.86 versus 10.91/10.97, with AU0 throughout. This is a small measured
cost and a near tie, not proof of exactly zero overhead. Corridor stays 8.36,
AU0. Room results above complete the controls. All native scene/repeat hashes
match in rows 70–183. There is no reduction in resolution or texture detail.

Classification: promising audio-health optimization with a measured small
crouch tradeoff; **experimental, source defaults unchanged**. Do not describe it
as a general FPS gain. No hardware median/p95/worst-frame or dynamic input
soak has been measured. Confidence is high for the observed starvation recovery
in the tested 64 ms buffer scene; limited for other poses, shorter buffers and
longest-quad deadlines. Falsify by repeatable nonzero candidate underruns,
geometry differences, or a larger delivery regression under the same controls.

The normal-gameplay test ROM is built from clean commit `2ff1d94`, with only
byte 32=1 and byte 34=2 patched over ordinary defaults; unsuccessful byte 33 remains 0.
Its `.ramtext` is byte-identical to this measured binary. Exact identities,
clean-build/test logs and artifact manifest are in `optimization-pass-2026-11-18/`.
The game ROM itself is not the fixed-scene benchmark; its free-play performance
has not been scored. The original user ROM and source defaults remain intact.
