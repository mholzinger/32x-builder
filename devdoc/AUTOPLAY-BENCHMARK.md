# Deterministic autoplay benchmark

This runs the existing attract bot, movement, collision, doors, procedural level
transitions, renderer, secondary CPU and audio service through the normal game
loop. It does not replace that loop with a synthetic camera path. Ordinary
attract mode remains unchanged; diagnostic byte 35 defaults OFF.

## Modes and storage

* `record`: fixed seed sequence; freeze after 128 normal game-loop inputs.
* `replay`: apply those 128 recorded inputs; freeze at the same simulation step.
* `soak`: keep exploring with the existing bot and retain a rolling trace.
* `--skip N`: run the seeded bot for N pre-roll steps, then capture/replay a
 128-step window. This reaches later maps without allocating a longer RAM tape.

The benchmark reuses the existing 4096-byte pacing ring as 128 serialized 32-byte
records, through an unsigned-byte view. Normal pacing-ring writes are disabled
only while this diagnostic is active. The module adds 80 bytes of exported
header plus two 32-bit private globals, before linker alignment; the ROM input
table is 272 bytes. The measured linker map ends ordinary allocations at
`0x0601c3a0`; the existing overlay still fits. The percentile helper uses a
256-byte local array only after capture. Runtime stack high-water is unmeasured.

ROM magic`AUTOPAD1` contains a big-endian base seed, pad count 128, pre-roll count,
and 128 16-bit pads. Generation n uses `base + n*0x9e3779b9` modulo 2^32.
Corridor pre-generation consumes one seed; entering that pre-generated map does
not consume another. Timer entropy is suppressed only in benchmark mode.

ROM generation defaults to FULL, split 160, pacing off, metrics off, and audio
on. Use `--resolution balanced`, `--adaptive-split` and `--paced` to validate
gameplay policy. The recorded quality is the effective forced mode; replay
refuses mismatched quality. `--wall-timers-off` skips only the DDA and main wall
emission probes, preserving pass totals, balancing and audio clocks. World simulation advances normally. Intro boxes are skipped; the existing
lobby entry still establishes the initial player/bot state. Collection starts
at procedural gameplay. The ULTRA rest-pair park is disabled. No source defaults,
normal gameplay resolution or vendor code are changed.

## Record, replay and compare

Always set the installed toolchain and use an explicit target to preserve the
user's main ROM artifact:

```sh
MARSDEV=/Users/mikeholzinger/src/marsdev/mars make TARGET=/tmp/autoplay release
python3 tools/autoplay_benchmark.py make /tmp/autoplay.32x \
  --mode record --output /tmp/record.32x
# Run record.32x in ares; dump the complete SDRAM, using this exact build's symbols.
ares-headless --frames 3000 --dump sdram:0:262144:/tmp/record.ram /tmp/record.32x
python3 tools/autoplay_benchmark.py read --symbols /tmp/autoplay.lst \
  --sdram /tmp/record.ram --output /tmp/record-trace.json
python3 tools/autoplay_benchmark.py make /tmp/autoplay.32x \
  --mode replay --trace /tmp/record-trace.json --output /tmp/a.32x
python3 tools/autoplay_benchmark.py make /tmp/autoplay.32x \
  --mode replay --trace /tmp/record-trace.json --solo 1 --output /tmp/b.32x
# Run both, dump each SDRAM, decode to a-trace.json / b-trace.json, then:
python3 tools/autoplay_benchmark.py compare /tmp/a-trace.json /tmp/b-trace.json
```

Generation writes a separate `.manifest.json ` with source/ROM hashes, seed,
pre-roll, flags, input trace hash and expected route fingerprint. A/B above
must differ only at diagnostic byte 32. To measure timed audio separately, keep
`--solo 1` in both arms and change only`--wall-audio 0` to `--wall-audio 2`
(byte 34). Do not compare separate source builds.

For a later window, record with `--skip 512`; replay derives that setting from
the trace. Pre-roll navigation remains bot-driven. The rolling route fingerprint
covers that prefix, so a changed pre-roll history is rejected, not assumed equal.

## What is verified and measured

Each row stores the input, seed, X/Y, angle, eye height, resolution mode and
transition phase before that input, plus render ticks, delivered vblanks,
primary wall/carpet ticks and the underrun snapshot. A separate frozen endpoint
stores X/Y, seed and packed angle/eye/resolution/phase AFTER the last input.
The verifier checks every retained route field and this endpoint. Thus a change
caused only by the last input is still detected. It also validates the rolling
FNV32 fingerprint; native captures can check the fingerprint without a RAM dump.
This is route verification, not a pixel, pitch, complete-world-state or
cryptographic identity proof. Renderer changes still need their pixel oracle.

Vblank intervals come from actual flip timestamps (`lastTick`'s top COMM12
word), including navigation and logic, rather than samples taken after those
costs. Steps that transition without the main render are identified separately;
the all-step distribution retains their duration, while the rendered-step
histogram excludes them. The first 8 global steps are warmup, not scored.
Later windows already have that warmup behind them.

The SDRAM reader emits full histograms, arithmetic mean, conventional median,
nearest-rank p95, maximum, bucket changes, and worst-step contexts. Render FRT
intervals spanning 20 or more vblanks are conservatively marked invalid to avoid
scoring a 16-bit timer wrap; vblank intervals remain usable. R ticks are primary
clock durations, including render barriers. No cross-CPU absolute timestamps
are subtracted. Underruns are accumulated from 16-bit unsigned deltas, handling wrap.

A soak uses a 128-slot ring. Once full, the reader always takes the newest
127 fully published rows, reserving the oldest slot against an in-progress
overwrite even before the writer publishes its pending flag. Total step/map/error
counts remain cumulative. The last missed-buffer step and its step-start seed
survive after their row rolls out: rerun a recording window around that step.
A new seed (`--seed 0x...`) provides different procedural coverage.

## Native MiSTer capture path

After a finite capture freezes, the program resets the framebuffer line table
and draws an opaque panel outside the measured interval. It shows completed
steps, route hash, underruns, invalid intervals, nearest-rank p50/p95/max for
R/V, last-error context, and V bins 1..15 plus 16+. Native p50 is the lower
nearest-rank value for an even sample count; the SDRAM JSON also gives the
conventional median. Numeric captions are five digits (hash/seed ten); use
SDRAM for very long runs whose cumulative counters exceed that display range.

```sh
python3 tools/read_autoplay_capture.py CAPTURE.png --manifest a.manifest.json
```

This accepts native 320 x 224 captures only, checks completion and the expected
route fingerprint BEFORE producing scores, and rejects non-exact font matches.
It flags raw render timings when invalid intervals occurred. Do not run it on
aspect-corrected ares screenshots. A synthetic font fixture tests its layout
and refusal paths; actual MiSTer output is now validated in the [hardware follow-up](AUTOPLAY-HARDWARE-2026-11-19.md).

The prepared bundle contains a/b/c ROMs, their manifests, launchers and
`experiments/autoplay/mister-sweep.sh`. Upload ROMs to
`/media/usb1/Games/S32X/`, MGLs to `/media/fat/`, then run the sweep ON MiSTer.
It captures a–b–b–a then b–c–c–b and restores an existing gameplay launcher.
Default settling is 90 seconds for the first window. Use`WAIT_SECS=300` for a
longer pre-roll; the decoder still refuses incomplete runs. Review
`RESTORE_MGL`/`PREFIX` if the installation uses other paths.

## Validation and limits

Run `make autoplay-bench-test autoplay-tools-test`, plus the existing eleven
host targets. Tests cover trace bounds, rolling/frozen publication, interval
censoring, underrun wrap, timing-independent fingerprints, one-byte generation,
route/endpoint refusal, and synthetic native-caption decoding.

[Recorded emulator validation](autoplay-benchmark-2026-11-19/results.json) and
exact ROMs/SDRAM/symbols are retained beside this document. Initial and later
replays validate moving, turning and a second-map window; the soak exercises
multiple real map transitions. This is not evidence that all doors, embedded
SMS games or fully crouched movement are covered by the selected routes.

Instrumentation has nonzero observer cost and can change audio phase; it is
common to each scored pair. Only same-binary replay arms are comparable.
Emulator timings are not hardware scores. SSH was unavailable during the initial
implementation. The subsequent [native hardware follow-up](AUTOPLAY-HARDWARE-2026-11-19.md)
validates the replay, captions and measured audio tradeoffs; continuous hardware
soaks and general free-play speedups remain unclaimed.
Ordinary autoplay, player-facing defaults, the original ROM and README edits
are preserved. The fixed-scene benchmark remains available for diagnosis.

## Final emulator validation, November 19

These are functional/model checks, **not MiSTer performance results**. Eight
final-source runs include initial recording, three initial replay arms, a
second-map recording after 512 pre-roll steps, its two replay arms, and a
9,000-emulator-frame rolling soak. Initial/later replay comparisons verify all
128 retained route states, the pre-roll fingerprint and final endpoint. The
pairs differ at exactly one diagnostic byte (offsets and ROM hashes in JSON).

| Replay | Completed steps | Full route fingerprint | Mean V | Median V | p95 V | Max V | Underruns |
|---|---:|---:|---:|---:|---:|---:|---:|
| a | 128 | 3919804072 | 3.875000 | 4.0 | 5 | 5 | 0 |
| b | 128 | 3919804072 | 3.866667 | 4.0 | 5 | 5 | 0 |
| c | 128 | 3919804072 | 3.866667 | 4.0 | 5 | 5 | 0 |
| later-a | 640 | 2203378607 | 4.312500 | 4.0 | 5 | 6 | 0 |
| later-b | 640 | 2203378607 | 4.335938 | 4.0 | 5 | 6 | 0 |

All three comparisons are modeled ties at this scale. The useful result is a
repeatable moving workload with refusal of invalid comparisons, not a new
speedup claim. The final soak completes 2,186 steps across five procedural maps,
retains 127 coherent rows and reports zero emulator underruns. Its retained
failure marker is therefore unset.

An earlier development instrumentation revision reported two emulator underruns,
last at step 1343 with step-start seed 1032992985; its exact ROM/dump/symbols and
snapshot are saved as `development-underrun-case.zip`. The changed instrumentation
layout/audio phase makes that **ineligible as a before/after control**. Do not
claim those two disappeared because of an optimization. The retained marker's
wrap/update behavior is covered by the C oracle even when a soak finds no errors.

Thirteen host targets pass. The tools suite includes five checks for one-byte
ROM generation, ordinary and last-step divergence refusal, safe reading during
an unpublished rolling overwrite, and native font/caption refusal. Native UI
layout is tested with a synthetic font fixture; the emulator summary is visually
inspected but its aspect-corrected image is not used for OCR or hardware scoring.

The hardware bundle is ready at
`autoplay-benchmark-2026-11-19/hardware-bundle.zip`. Initial implementation was emulator-only because SSH was unavailable. The
[subsequent hardware pass](AUTOPLAY-HARDWARE-2026-11-19.md) now records 16 verified
comparisons on the TV/office units, including an actual eye 40 movement profile.
Source defaults remain unchanged; consult the measured tradeoffs before promotion.

Clean-checkout verification: commit `45a1cd3` builds with the explicit installed
MARSDEV and passes all 13 targets, including the five Python tool checks. The
new diagnostic remains OFF; compiled default nonzero bytes remain 28/30 only.
Clean build/test logs and hashes of the exact source files are retained with
the results. User README and original ROM edits remain outside the commit.
