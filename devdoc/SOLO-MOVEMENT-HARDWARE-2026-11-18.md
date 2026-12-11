# MiSTer validation of solo movement mixing — 2026-11-18

The office MiSTer became reachable again. Measured the exact archived
`solo-movement-2026-11-18/measured-inputs.zip` ROMs, not a rebuild. Each pair
differs only at `DIAGCFG1 + 32` (offset 436628). ROM SHA256 identities are in
the existing walking/crouch manifests and verification JSON. Core launch uses
`_Console/S32X`; installed file is `S32X_20260603.rbf`. Capture filenames carry
the rig's clock. No physical SH7604 or Saturn claim follows from FPGA results.

Authored fixed scenes, FULL resolution, split160, pacing off, audio on, fixed
world clock, warm8/sample64. Both arms retain ceiling DIVU and quiet fill.
Each scene runs A–B–B–A with a fresh load, 28 seconds to settle and two seconds
for capture. G/R/V/W/L are frozen means; V is vblanks per rendered frame.
AU is the live cumulative underrun count at capture, outside the sample window.

| Scene | Arm/take | G | R | V | W | L | AU snapshot |
|---|---|---:|---:|---:|---:|---:|---:|
| room | 0/t0 | 2499 | 19339 | 8.00 | 7099 | 0 | 0 |
| room | 1/t1 | 2500 | 18176 | 8.00 | 7238 | 0 | 0 |
| room | 1/t2 | 2499 | 18240 | 8.00 | 7280 | 0 | 0 |
| room | 0/t3 | 2498 | 19403 | 8.00 | 7181 | 0 | 0 |
| corridor | 0/t0 | 770 | 20656 | 8.38 | 12327 | 728 | 0 |
| corridor | 1/t1 | 770 | 20631 | 8.36 | 12316 | 729 | 0 |
| corridor | 1/t2 | 771 | 20468 | 8.36 | 12170 | 720 | 0 |
| corridor | 0/t3 | 770 | 20514 | 8.36 | 12222 | 722 | 1 |
| crawl | 0/t0 | 1809 | 26391 | 10.72 | 7096 | 0 | 0 |
| crawl | 1/t1 | 1808 | 25908 | 10.00 | 7080 | 0 | 0 |
| crawl | 1/t2 | 1809 | 25908 | 10.00 | 7079 | 0 | 0 |
| crawl | 0/t3 | 1809 | 26424 | 10.80 | 7094 | 0 | 0 |
| partitions | 0/t0 | 713 | 38326 | 14.38 | 22674 | 0 | 107 |
| partitions | 1/t1 | 713 | 35832 | 14.00 | 22872 | 0 | 122 |
| partitions | 1/t2 | 713 | 35806 | 14.00 | 22858 | 0 | 121 |
| partitions | 0/t3 | 713 | 38325 | 14.38 | 22667 | 0 | 107 |

## Findings

* Genuine crouched crawl crosses a delivery boundary: baseline 10.72/10.80
  vblanks versus candidate 10.00/10.00. R is 26391/26424 versus 25908/25908.
  All four AU snapshots are zero. This is a repeatable fixed-scene hardware
  improvement despite the small render-tick difference. It is not a claim
  about sustained free-walking FPS or unmeasured p95/worst-frame behavior.
* Room R falls from 19339/19403 to 18176/18240, but V remains 8.00: no delivered
  frame-rate improvement in this view.
* Voice-active corridor is effectively tied. One closing baseline capture
  reports AU=1; the other three report zero.
* Partitions improves V from 14.38/14.38 to 14.00/14.00, but audio is unhealthy
  in BOTH arms. Baseline AU=107/107; candidate=122/121 after approximately the
  same run duration. These are cumulative snapshots, not normalized rates;
  neither arm passes a zero-underrun acceptance criterion here.

All scene pairs and repeats have an identical RGB hash for rows70–183, outside
benchmark/Genesis HUD text. This proves that compared region only; it is not
an assertion about every presented frame or the obscured rows. The existing
4,096-fixture mixer oracle supplies full sample/cursor equivalence.

**No default promotion.** Below-10% tick changes remain small/inconclusive as
standalone timing evidence. The explicit vblank boundaries are useful positive
hardware evidence, but partition audio starvation requires separate work before
calling the candidate ready for general play. Hypothesis from source: the long
wall pass has no in-pass audio checkpoints, so it can exceed a PWM buffer deadline.
This diagnosis needs its own one-byte experiment; it is not established by AU alone.

Confidence: high for decoded counters, paired identity and fixed-scene boundary
crossings; moderate for generality. Falsify with fresh A–B–B–A loads, identical
poses/settings and different outcome ranges, or by finding non-identical audio
samples/pixels. Hardware per-frame median/p95/worst and dynamic input remain
unmeasured here.

## Reproduce

Native PNGs, exact decoded results and sweep are under
`solo-movement-2026-11-18/hardware/`. The exact-font reader rejects mismatches:

```sh
python3 tools/read_native_benchmark.py CAPTURES/*.png
```

This reads SH-2 font captions separately from the Genesis tile font. The latter
uses tiles2–11 (`mars.c:NextChr`), not ASCII offsets; AU is x168/y184. Do not use
these coordinates on aspect-corrected emulator images. Original ROM artifacts,
source/symbol identities and host oracles remain in the preceding experiment.
