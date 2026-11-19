# Optimization pass and hardware handoff — 2026-11-18

Completed 64 fresh-load MiSTer captures (sixteen A–B–B–A scene sweeps) and 30
additional 1,200-frame emulator runs. Every scored comparison uses one source
binary with one diagnostic byte changed. The office MiSTer was reachable again;
these are FPGA measurements, not physical SH7604/Saturn measurements.

## Concrete result

A separate normal-gameplay test ROM is ready at
`rom/backrooms-optimized-2026-11-18.32x`, with exact solo movement mixing ON
(byte 32=1) and elapsed-time-gated wall audio ON (byte 34=2). Unsuccessful carpet
stride stays OFF (byte 33=0). No resolution/detail overrides are set. Ordinary
source defaults and the user's original ROM/README edits remain unchanged.

Built from clean commit `2ff1d94`; all eleven host checks pass. Its `.ramtext`
is byte-identical to the measured timed build. SHA256:
`592b3cde78bbdc59a13671072134ea81a9a7c16221ac30efb8502f20dba1550f`.
A separate launcher is `/media/fat/backrooms-optimized-2026-11-18.mgl` on MiSTer;
ROM is `/media/usb1/Games/S32X/backrooms-optimized-2026-11-18.32x`.
The remote ROM hash matches. The rig is left running this test ROM; a startup
smoke capture is saved with the artifact manifest. See the artifact manifest and clean logs under
`optimization-pass-2026-11-18/`. No push, tag, release or vendor edit occurred.

This is an experimental play-test build, not a general frame-rate claim.
The small crouch cost below is retained explicitly. Fixed-pose frame delivery
includes the benchmark HUD; ordinary free-play performance has not been scored.

## Candidates and decisions

| Candidate | Source commit | Measured result | Decision |
|---|---|---|---|
| Exact solo movement mixer | `9c17d3f` | Crouched fixture: V10.72/10.80 →10.00/10.00; partitions 14.38 →14.00, but dense audio still underruns | Enable only in separate test ROM |
| Exact carpet stride DIVU | `38e5319` | All four scenes lack a repeatable delivery improvement; room 8.03 →8.11/8.09 | Keep OFF; rejected for promotion |
| Unconditional wall audio, mode 1 | `e397f91` | Dense AU129/130 →0/0 at V14.00; crouch 10.00 →10.45 | Keep OFF; reject global use |
| Timed wall audio, mode 2 | `2ff1d94` | Dense AU130/129 →0/0 at V14.00; crouch 10.88/10.86 →10.91/10.97 | Experimental test ROM; small measured tradeoff |

V is mean delivered vblanks per rendered benchmark frame, never converted into
free-play FPS. AU is the cumulative underrun count at the ~28-second capture,
not a normalized rate or the frozen 64-frame sample-window total. Values from
separate source layouts are not controls for one another. Sub-10% tick shifts
alone are treated as ties; explicit vblank crossings and underrun recovery are
reported separately.

### Solo mixer

The only active PWM voice selects footsteps/crawl drag once per buffer, avoiding
inactive mixing and soft clipping in the sample loop. Compile-time amplitude
bounds and 4,096 real-mixer fixtures prove sample/cursor/event equivalence.
Hardware measurement record: `43eafbf`.
[Full hardware results](SOLO-MOVEMENT-HARDWARE-2026-11-18.md).

The crouched fixed fixture uses eye 64; normal fully crouched gameplay targets 40.
This is not a measurement of a dynamic full-crouch walk through the level.
Room render time drops but delivery stays 8.00. Corridor is effectively tied.

### Carpet substitution: do not repeat

Two libgcc signed `/320` calls per retained carpet row looked promising in
disassembly. Magnitude DIVU plus sign restoration is exact over the 32-bit
input range (quotient-boundary/extrema/random oracle, UBSan), but no hardware
scene improves delivery. The sampled room carpet counter rises 3788/3803 to
3859/3854. Do not enable it on the strength of the instruction argument.
Complete follow-up record: `2efd247`.
[Full evidence](CARPET-STRIDE-2026-11-18.md).

### Audio deadline: recovered bottleneck

The secondary services PWM before walls, then could spend longer than a buffer
inside one wall pass. Moving refill opportunities between complete quads removes
the observed dense-view starvation without changing pixels or mixer math.
Always doing so shifts work into a healthy short pass and regresses crouch;
that measured failure is preserved in `1128f41`.
[Unconditional results](WALL-AUDIO-2026-11-18.md).

Mode 2 checks the on-chip FRT between quads and services audio after 8000 ticks
(~44.5 ms). In its OWN paired binary, dense delivery stays 14.00 with zero
candidate underruns in both repeats; room stays 8.00 and corridor 8.36, AU0.
Crouch has a small cost (under 1% in mean delivery), not exactly zero overhead.
[Complete timed results](WALL-AUDIO-TIMED-2026-11-18.md).

The tested buffer is 64 ms. This is not a hard deadline guarantee: a long single
quad, another pass, or the diagnostic 16 ms buffer can still miss a refill.
Hardware median/p95/worst-frame distributions and dynamic-input soaks remain
unmeasured. Native image hashes match every arm/repeat in rows 70–183; emulator
bank 0 rows 70–223 also match in all 15 new pairs. This establishes those regions,
not every presented frame or pixels hidden by the diagnostic text.

## Measurement corrections carried forward

The external baseline handoff's ceiling-divider null read walls+CARPET from
`0x0600d506`; ceiling is separately at `0x0600d50a` in that baseline. Corrected
reads show the ares recompiler ceiling 684→529 and interpreter 709→541. This
falsifies that particular claim of divider blindness; it does not establish
accurate cache/bus/hardware timing. See `70b5399` and
[the audit](OPTIMIZATION-AUDIT-2026-11-18.md).

The current decoder is IMA ADPCM, not the stale Speex description. FRT Phi/128
wraps at ~364.6 ms, not 91 ms. Poll-gap telemetry is an upper bound, not an actual
command-wait duration. The added profiler keeps already-ACKed observations
censored, freezes 64 samples, and resolves every dumped global from the EXACT
build's symbol map. Schema 2 includes per-frame render/vblank arrays in emulator
SDRAM dumps. No absolute timestamps from separate CPUs are subtracted.

Native capture decoding now uses both project fonts. Genesis HUD digits live
in tiles 2–11 (`mars.c:NextChr`), not ASCII offsets. Run:

```sh
python3 tools/read_native_benchmark.py CAPTURES/*.png
```

All 64 native PNGs, exact decoded G/R/V/W/L and AU, manifests/ROM hashes, sweeps,
measured ROM archives, exact symbol maps, emulator dumps and host logs are kept
beside each candidate report. Hardware count is 16 captures per candidate.
No screenshot OCR is used on aspect-corrected emulator frames.

## Remaining validation and prior claims

Before any source-default promotion, test fully crouched eye 40 and dynamic
turning/walking, longer dense audio soaks, and actual hardware frame-time tails.
The test ROM makes that work directly reviewable. Capture free-play outcomes
separately from fixed-scene benchmark scores. Investigate other long passes only
if their underruns remain after this wall-specific fix; a broader scheduling
state machine is not justified merely by the old Speex diagnosis.

No new independent validation of the historical 21% contention tax, calibrated
BlastEm multiplier, or physical SH-2 cache timings was performed. The documented
cache/span/DMA/furniture dead ends were not repeated. New vendor integrations
were not promoted: the useful recovered bottleneck here was an engine audio
deadline, while the apparently attractive arithmetic substitution measured flat.
