# Current baseline audit — November 18, 2026

Baseline `c1f5aa4`, build-332, version date 20261118. Built using explicit
`MARSDEV=/Users/mikeholzinger/src/marsdev/mars` and `TARGET=/tmp/...` so the
user's ROM artifact and README edits remain untouched. All eight handoff host
oracles pass. No renderer/audio defaults or vendor source changed in this audit.
MiSTer is unavailable; **no hardware performance or FPS claim is made**.

## Corrected ceiling control

The handoff correctly identifies `prof_pass_ceil` at `0x0600d50a`, but its
example dumps four bytes starting at `0x0600d506`. Those words are **walls and
carpet**, not walls and ceiling:

| Counter | Address |
|---|---|
| prof_pass_walls | 0x0600d506 |
| prof_pass_carpet | 0x0600d508 |
| prof_pass_ceil | 0x0600d50a |

Repeating the fixed corridor control at frame 600, using separate two-byte dumps:

| Execution core | Divide | Walls | Carpet | Ceiling |
|---|---|---:|---:|---:|
| ares recompiler | software | 4438 | 2225 | 684 |
| ares recompiler | hardware | 4440 | 2225 | 529 |
| ares interpreter | software | 7649 | 2243 | 709 |
| ares interpreter | hardware | 7650 | 2243 | 541 |

The ROMs differ at exactly one byte: `0x6a500`, diagnostic 28. Ceiling saves
155 modeled ticks under the recompiler and 168 under the interpreter. The
reported null was a read of the unchanged carpet counter. It does **not**
establish divider blindness in ares. It also does **not** establish accurate
hardware latency, cache/bus timing, or a delivered-vblank improvement. No new
hardware vblank-boundary result exists for this audit.

[Results and ROM SHA256 identities](optimization-audit-2026-11-18/results.json).
The historical MiSTer 979→769 capture remains separate historical evidence,
not a measurement of this newly built baseline.

`tools/read_benchmark_memory.py` now reads each global by its own symbol from
the exact build's `.lst`. It accepts a complete SDRAM dump, verifies range and
width, and prints addresses alongside values. No emulator screenshot OCR and no
assumption that adjacent counter names have adjacent addresses:

```sh
ares-headless --frames 600 --dump sdram:0:262144:/tmp/ram.bin corridor-1.32x
python3 tools/read_benchmark_memory.py --symbols /tmp/baseline.lst --sdram /tmp/ram.bin
```

## Current audio findings and proposed first candidate

`sh_src/sound.c:325` is an IMA ADPCM decoder. It tops up a ring in 160-sample
chunks (up to eight per call). Speex latency comments in the dispatcher and
shared metrics are historical. At the fixed corridor pose, voice decoding is
active; at the other three authored benchmark poses it is out of range.

The existing counters show different kinds of work. In the ares recompiler,
corridor walking at frame 600 reports an idle-decode maximum of 403 and a pump
maximum of 1365, with zero reported DMA underruns. These are **emulator diagnostic
values, not hardware milliseconds**. They identify the current code paths to
investigate; they are not a new scoring result. All sampled cases report zero
DMA underruns. The cumulative event counts and snapshots are saved in results.

`sec_dispatch_late` is the **gap between consecutive slave polls**, an upper
bound on a command's unnoticed time. A gap above 1000 does not prove that the
command itself waited 1000 ticks. Also, `secondary_render_ticks` begins after
the command is noticed (`s_main.c:135`), whereas the primary's half timer begins
earlier (`raycast.c:11109`). The direction of split-controller bias should be
measured, not inherited from the old Speex explanation.

Proposed sequence, before changing scheduling:

1. Measure primary-clock doorbell→ACK duration separately for HALF and TAIL,
   alongside slave work time, primary barrier wait, ring headroom, and fill
   events. Use accumulated distributions for bimodal audio work. Do not subtract
   absolute timestamps from the two independently initialized FRTs.
2. Establish whether ADPCM top-ups or non-preemptible PWM fills create the
   relevant tail. Read both the actual round trip and the current poll-gap
   upper bound, rather than treating them as the same metric.
3. If fills dominate, prototype cooperative **PWM filling**, not another
   whole-frame decode gate: snapshot per-buffer event/volume state once, emit
   bounded sample slices, check pending render work between slices, and publish
   buffer-ready only after completion. Retain the buffer deadline and an urgent
   refill path. A command check alone must not create ring starvation.
4. Prove complete sample-buffer and voice-cursor/state equivalence against the
   current mixer, then test unchanged images and underruns. Compare one-byte
   A/B arms on all four fixed scenes, standing and walking. Score delivered
   vblanks on hardware before changing any default.

This is a design proposal, not an implemented scheduling change or a win claim.
It targets avoidable stalls/critical-path work while preserving resolution.
If the current short ADPCM path no longer creates meaningful dispatch delay,
close that historical diagnosis and move to the current dominant passes.

## Other handoff correction

At 179,766 FRT ticks/s (Φ/128), 65,536 ticks span approximately **364.6ms**.
The ~91ms window belonged to Φ/32. `m_main.c:313` has the correct current
prescaler/window; its later ~91ms HUD comment and section 3 of the external brief
are stale. Audit overflow heuristics using the actual prescaler before relying
on slow-frame tail statistics.

Confidence: high for symbol identities, one-byte construction, decoder identity
and the observed ares control results. Falsify by rebuilding the tagged baseline
with the specified compiler and dumping the independently resolved ceiling
symbol under both arms. Hardware relevance remains unvalidated.
