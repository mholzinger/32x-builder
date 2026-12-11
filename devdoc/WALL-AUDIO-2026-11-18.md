# Bounded wall-column audio checkpoints — 2026-11-18

Motivation: the solo-movement hardware sweep found >100 cumulative PWM underruns
in the dense partition view after 28 seconds. `s_main.c` services audio before
walls, then runs the entire secondary wall pass without a checkpoint. The
primary wall pass measures approximately 22,700 ticks in that view, already
longer than a 64 ms PWM buffer. The secondary's exact longest interval was not
independently captured; this is a falsifiable starvation hypothesis.

Implementation: `raycast_draw_walls` takes an explicit `audio_checkpoints`
argument. The primary passes zero. The secondary passes diagnostic byte 34.
Before every fourth completed quad group (16 screen columns), call the existing
`amb_pump`; all geometry state stays live and drawing resumes at the same column.
There are no new PCM buffers, decoder gates, intermediate command acknowledgments,
or mixer arithmetic changes. Each checkpoint runs before a new quad's DIVU
work. This is a bounded number of columns, **not a hard time/deadline guarantee**.
A pathological single column or another long pass can still starve audio.

`WALLPWM1` advertises the 35-byte configuration. Byte 34 defaults OFF. The
experiment generator's `--with-solo-movement` enables byte 32 in BOTH arms;
byte 33 (unsuccessful carpet experiment) stays OFF. Wall pairs differ only at
byte 34. No default, viewport, texture detail or row/column sampling changes.

All eleven host checks pass, including 4,096 real-mixer equivalence fixtures
and signed carpet arithmetic with UBSan. Five 1,200-frame emulator pairs cover
four standing-height walking scenes plus genuine crouch. The bank 0 geometry
window, rows 70–223, is identical in every pair; sampled underruns are zero in
both arms. That emulator result does not reproduce the hardware's starvation.
Frozen mean R/V100 (A→B): corridor 9412/500→9421/500; room 9680/500→9686/500;
standing-height crawl 17149/700→17149/700; partitions 12799/600→12820/600;
genuine crouch 16223/700→16223/700. Modeled vblank delivery is unchanged.

The measured-input archive contains exact ROM pairs, symbols, SDRAM/DRAM dumps,
and the source patch from `38e5319`. JSON includes raw per-frame samples and
censor-aware dispatch statistics. Reproduce with:

```sh
python3 tools/gameplay_benchmark_ab.py ROM.32x --experiment wall-audio \
  --with-solo-movement --motion --output-dir /tmp/wall-pairs
```

Use `--crouch --scene 3` for genuine crouched walking. Completed native hardware results follow below. Unconditional checkpoints
remain OFF because of the measured crouch regression. Compare
wall checkpoints within THIS binary; previous source layouts are not controls.

## Completed unconditional hardware experiment

Same binary, byte 34=0/1, solo mixing ON in both arms. Four scenes A–B–B–A,
fresh loads, settle 28 seconds, native exact-font decoding. G/R/V/W/L are the
existing frozen means; AU is the cumulative snapshot at capture.

| Scene | Arm/take | G | R | V | W | L | AU |
|---|---|---:|---:|---:|---:|---:|---:|
| partitions | 0-t 0 | 714 | 35992 | 14.00 | 23214 | 0 | 129 |
| partitions | 1-t 1 | 714 | 36169 | 14.00 | 22913 | 0 | 0 |
| partitions | 1-t 2 | 714 | 36176 | 14.00 | 22923 | 0 | 0 |
| partitions | 0-t 3 | 714 | 35964 | 14.00 | 23209 | 0 | 130 |
| corridor | 0-t 0 | 770 | 20511 | 8.36 | 12012 | 744 | 0 |
| corridor | 1-t 1 | 771 | 20354 | 8.36 | 11740 | 706 | 0 |
| corridor | 1-t 2 | 771 | 20357 | 8.36 | 11753 | 706 | 0 |
| corridor | 0-t 3 | 771 | 20504 | 8.36 | 12009 | 744 | 0 |
| crawl | 0-t 0 | 1811 | 25966 | 10.00 | 6828 | 0 | 0 |
| crawl | 1-t 1 | 1811 | 26341 | 10.45 | 6802 | 0 | 0 |
| crawl | 1-t 2 | 1811 | 26348 | 10.45 | 6796 | 0 | 0 |
| crawl | 0-t 3 | 1811 | 25961 | 10.00 | 6827 | 0 | 0 |
| room | 0-t 0 | 2503 | 18167 | 8.00 | 7126 | 0 | 0 |
| room | 1-t 1 | 2500 | 18237 | 8.00 | 7096 | 0 | 0 |
| room | 1-t 2 | 2503 | 18235 | 8.00 | 7100 | 0 | 0 |
| room | 0-t 3 | 2502 | 18199 | 8.00 | 7156 | 0 | 0 |

Dense partitions: AU129/130 →0/0, delivery 14.00 in all four runs. The tested
geometry region (rows 70–183) matches across every arm/repeat in all four scenes.
Corridor remains 8.36 vblanks, AU0 throughout. Crouch regresses 10.00→10.45 despite
AU0 in both arms. Therefore **do not promote unconditional checkpoints**.
They fix one real deadline miss but move work into the critical path of a
healthy short wall pass. Room results above also remain part of the record.

A separate elapsed-time-gated refinement will be tested in the same diagnostic
byte's mode 2. Its own binary/pairs must supply the control; these absolute
numbers are not controls for a changed layout. No frame-tail distribution or
dynamic gameplay result has been obtained on hardware in this experiment.
