# Solo movement mixer experiment — 2026-11-18

Implemented on baseline audit commit `70b5399`. Experimental diagnostic byte 32,
**disabled by default**. No resolution or renderer-quality changes.

When footsteps or crouch drag are the only active PWM voice, choose the voice
once per buffer and omit inactive per-sample mixing and soft clipping. Compile-time
amplitude bounds prove the output stays inside both clipping knees. Event
latching, resampling, wrapping and DMA-ready publication retain the original rules.
Other active voices fall back to the original mixer.

## Functional validation

All ten host targets pass (eight existing, dispatch-profile, solo-movement).
The real mixer oracle compares samples and serialized playback/event state across
4,096 fixtures, including every gain, running/walking, two buffer lengths,
standing/crouched movement, wraps, and mixed-effect fallback. Candidate branch
executes 4,161 times; reference executes zero. Separate Clang/GCC15 and AddressSanitizer
runs also passed before the telemetry-only extension.

Twelve 1,200-frame ares recompiler runs cover six paired poses. Every pair differs
at exactly diagnostic byte 32. All six native SH-2 snapshots have identical full
4,096-byte PWM buffers and playback cursors, completed fills, and zero underruns.
Geometry rows 70–223 match in bank 0 for every pair. Bank 1 differs in three
pairs at this arbitrary cutoff; this is not a complete presented-frame proof.
No renderer code changed except extending its diagnostic initializer.

## Modeled results, not hardware scores

The existing fixed-pose benchmark warms 8 frames and freezes 64 samples: FULL,
fixed split 160, pacing off, audio on. Both arms use hardware ceiling divide and
the existing quiet-fill shortcut. The added schema-2 arrays record each render
interval and vblank count; the reader checks their rounded means against the
frozen totals. p95 is nearest-rank sample 61 of 64; worst and median are in JSON.
No absolute timestamps from different CPUs are subtracted. Already-completed
commands remain censored in dispatch statistics.

| Pose / scene | Mean render ticks | Render p95 | Vblank p95 |
|---|---:|---:|---:|
| walking / corridor | 9439 → 9441 | 9908 → 9914 | 5 → 5 |
| walking / room | 10053 → 9651 | 10325 → 9789 | 5 → 5 |
| walking / crawl | 17656 → 16966 | 17742 → 17021 | 8 → 7 |
| walking / partitions | 13503 → 12931 | 13767 → 12954 | 6 → 6 |
| crouch / crawl | 16174 → 15981 | 16402 → 15989 | 7 → 7 |
| standing / room | 9470 → 9470 | 9540 → 9540 | 5 → 5 |

Mean render changes are below the handoff's 10% emulator threshold: classify the
candidate as timing-inconclusive pending MiSTer. The standing control is identical;
the voice-active corridor control is effectively unchanged. Some movement tails
shrink, but vblank p95 improves only in the standing-height crawl fixture, which
is **not genuine crouched crawling**. Genuine crouch stays at seven vblanks.
There is no established hardware speedup and no default promotion.

Instrumentation/layout changes perturb absolute emulator timings: compare only
the paired ROMs archived here, not previous telemetry builds. These short,
fixed-pose windows cannot establish sustained gameplay smoothness or physical
cache/bus costs. Hardware validation must include audio, presented frames,
median/p95/worst, and delivered-vblank boundaries before enabling this path.

## Reproduce and continue

Use `MARSDEV=/Users/mikeholzinger/src/marsdev/mars make release` with an explicit
`TARGET=/tmp/...`; run `make solo-movement-test dispatch-profile-test`.
Generate pairs with `tools/gameplay_benchmark_ab.py --experiment solo-movement
--motion` (or `--crouch`; omit both for standing), then run:

```sh
ares-headless --frames 1200 --dump sdram:0:262144:run.ram ROM.32x
python3 tools/read_dispatch_profile.py --symbols EXACT-BUILD.lst --sdram run.ram
```

`solo-movement-2026-11-18/` preserves pair manifests and SHA256 identities,
raw per-frame JSON, native-state comparison hashes, exact measured symbols,
host output, and compressed measured ROMs/SDRAM/DRAM. Build-count/date/SHA strings
can change on rebuild; use the archived binaries for these exact results.

Next optimization work should use the measured critical path: wall/carpet work
and shared-bus contention, with cooperative audio filling considered only if
hardware dispatch tails justify its additional state machine. Avoid rerunning
the handoff's rejected cache/span/DMA experiments. This candidate removes actual
redundant work without sacrificing image quality, but its deployment remains
conditional on hardware evidence.
