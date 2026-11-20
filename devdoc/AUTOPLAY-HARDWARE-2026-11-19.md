# Autoplay validation on MiSTer — November 19, 2026

**The deterministic replay now works on hardware.** Sixteen fresh-load captures
plus one preflight match their expected route and final-endpoint fingerprints.
The native caption reader decodes completion, histograms, timing percentiles and
underruns exactly. No native interval was marked invalid.

The timed wall-audio arm reports zero underruns in all six candidate runs.
Controls report 1–2, 35–39, and 8–9 across the three profiles. This is a repeatable
reported PWM-starvation improvement, not proof of a general graphics-speed gain.
No source default, render code, resolution, texture sampling or vendor changed
in this hardware pass. Existing README and main ROM edits remain untouched.

## Units and controls

The TV and office names resolve to **different MiSTers**. Initial standing and
fully crouched comparisons use the TV unit; the later-map comparison uses the
office unit. Never pool their absolute timing values or treat different routes
as controls. Both installed S32X_20260603.rbf files have SHA256:
`da7694406c4268aedeb7d5789bf20eb5502c2eff45c1fdedb009f217709b9d9a`.

Each experiment compares the exact same executable, with one diagnostic byte
changed. Both arms keep FULL, fixed split 160, pacing off, normal world simulation,
metrics off and the default 64 ms audio buffers. The summary is drawn after capture
has frozen. A=solo off/timed off; B=solo on/timed off; C=solo on/timed mode 2.

* Standing-height motion: A–B–B–A tests byte 32; B–C–C–B tests byte 34. Settle 60 seconds per load.
* Later map: B–C–C–B tests byte 34 after 512 pre-roll inputs plus 128 replay inputs.
  Settle 120 seconds. This includes a deterministic transition into map 2.
* Crouch: B–C–C–B tests byte 34 with real A+B crouch and alternating 8-input
  left/right strafe segments. The new reference is recorded through the real
  movement/collision code before hardware use. All 120 scored reference samples
  have eye 40, and every consecutive input moves the player. This is a controlled
  crouch/strafe stress replay, not a claim that the unmodified attract bot
  naturally selected that path. Settle 60 seconds.

Standing/crouch score 120 rendered intervals after the first 8 warmup steps; the
later window scores 128, already warmed by its pre-roll. AU counts every missed
buffer after collection begins, including warmup/pre-roll. Thus later AU covers
640 inputs, whereas its delivery histogram covers only the retained 128.

## Results

V is delivered vblanks per rendered frame. Means and conventional medians below
are reconstructed from the complete native histograms. R is the native lower
nearest-rank p50/p95/maximum in FRT ticks. No ticks are converted into free-play
FPS, and no quantile summaries are pooled as if they were raw samples.

| Profile / unit | Arm/take | Mean V | Median V | p95 V | Max V | AU | R p50/p95/max |
|---|---|---:|---:|---:|---:|---:|---|
| standing / TV | a/0 | 7.666667 | 8.0 | 9 | 10 | 2 | 21451/24651/28577 |
| standing / TV | b/1 | 7.666667 | 8.0 | 9 | 10 | 1 | 21396/24739/28157 |
| standing / TV | b/2 | 7.666667 | 8.0 | 9 | 10 | 1 | 21382/24758/28166 |
| standing / TV | a/3 | 7.666667 | 8.0 | 9 | 10 | 2 | 21424/24655/28486 |
| standing / TV | b/4 | 7.633333 | 8.0 | 9 | 10 | 2 | 21386/24377/28571 |
| standing / TV | c/5 | 7.658333 | 8.0 | 9 | 10 | 0 | 21296/24697/27291 |
| standing / TV | c/6 | 7.683333 | 8.0 | 9 | 10 | 0 | 21366/24590/28576 |
| standing / TV | b/7 | 7.666667 | 8.0 | 9 | 10 | 1 | 21393/24742/28166 |
| later map / office | b/0 | 8.703125 | 9.0 | 11 | 11 | 39 | 23984/29961/30850 |
| later map / office | c/1 | 8.648438 | 8.0 | 11 | 11 | 0 | 23987/29905/30846 |
| later map / office | c/2 | 8.632812 | 8.0 | 10 | 11 | 0 | 23975/29531/30821 |
| later map / office | b/3 | 8.718750 | 9.0 | 11 | 11 | 35 | 24071/29919/30848 |
| crouched 40 / TV | b/0 | 7.033333 | 7.0 | 8 | 8 | 9 | 19574/20902/21129 |
| crouched 40 / TV | c/1 | 7.100000 | 7.0 | 8 | 8 | 0 | 19690/21034/21216 |
| crouched 40 / TV | c/2 | 7.116667 | 7.0 | 8 | 8 | 0 | 19859/21047/21175 |
| crouched 40 / TV | b/3 | 7.025000 | 7.0 | 8 | 8 | 8 | 19573/20886/21052 |

### What survived the repeated controls

**Solo mixer:** standing-height route mean delivery is 7.666667 in both baseline runs
and both candidates, with p95/worst 9/10 throughout. AU falls 2/2→1/1. This route
shows no delivered-frame improvement from solo mixing.

**Timed wall audio, standing:** AU1–2→0/0. Mean V ranges overlap and p95/worst
stay 9/10. Classify delivery as tied; audio-health improvement repeats.

**Timed wall audio, later map:** AU39/35→0/0. Means fall 8.703125/8.718750 to
8.648438/8.632812, less than 1%. Medians cross 9→8, but this is a histogram
boundary crossed by a few frames, not an 11% general speedup. Candidate p95 is
11/10 against 11/11; worst remains 11. Do not claim a repeatable worst-tail gain.

**Timed wall audio, actual crouch 40:** AU9/8→0/0. Mean V rises 7.033333/7.025000
to 7.100000/7.116667: approximately 0.95–1.30% cost, depending on repeat pairing.
Median/p95/worst stay 7/8/8. This is an explicit small average-delivery tradeoff,
not a cost-free optimization. It closes the earlier eye 64-versus-eye 40 coverage
gap for this controlled movement profile, not for all crouched gameplay.

The screenshot pixels outside the summary panel are identical within every
profile and repeat. This establishes the compared endpoint regions, not every
pixel presented during the route. Route fingerprints are not cryptographic or
complete-world-state checks, and native waveform recordings were not taken.
Reported PWM underruns are the measured audio-health signal.

## Decision and next measurement

Keep mode 2 in the separate optimized play-test build; the hardware evidence now
supports its starvation fix across moving, later-map and fully crouched cases.
Source defaults remain unchanged. These short finite runs do not replace a long
continuous audio soak, and diagnostic 16 ms buffers remain unvalidated.

There is no broad walking-FPS improvement here. To pursue that, measure native
per-pass/wait costs at the route's expensive steps and test rendering work/bus
scheduling or CPU balance with another one-byte control. The replay is now a
validated moving workload for that work. Also measure the existing BALANCED and
paced gameplay profile separately: these comparisons deliberately use FULL and
bypass pacing for attribution. Do not repeat the rejected cache/span/DMA/stride
experiments merely because the new workload is available.

## Reproduce and restore

`autoplay-benchmark-2026-11-19/hardware-home/` contains the unmodified PNGs,
per-run data, manifests, native histograms, scripts, core identity and additional
later/crouch ROM bundles. The standing inputs remain in the original hardware
bundle. The parser verifies the tape hash, exact one-byte ROM differences,
completion/fingerprint, expected sample count and histogram/quantile consistency:

```sh
python3 devdoc/autoplay-benchmark-2026-11-19/hardware-home/analyze.py
python3 devdoc/autoplay-benchmark-2026-11-19/hardware-home/analyze.py --later
python3 devdoc/autoplay-benchmark-2026-11-19/hardware-home/analyze.py --crouch
```

Pilot capture is preflight only, excluded from the 16 scored comparisons. ROM
SHA256 identities were verified against the uploaded files. TV restored its
original MENU core after both sweeps; office restored the prior optimized-game
launcher. No push, tag or release was performed.
