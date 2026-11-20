# Wall timing probe overhead

Diagnostic byte 37 skips only the per-ray DDA and main wall-emission FRT
register reads. The shader, DDA, detail, sampling, output writes, overlay/LUT
timers, pass timers, adaptive balancing and audio clocks retain their behavior.
Disabled subpass totals become zero. Default remains detailed timing until
validation with more routes. No resolution reduction.

Office MiSTer, BALANCED, fixed split 160, solo mixer 1, timed wall audio 2,
pacing off. Same executable differs at byte 37 only, A/B/B/A fresh loads.
128-input seeded moving replay, 120 scored steps, verified hash1496895023.

| Metric | Probes on, two controls | Probes off, two repeats |
| --- | --- | --- |
| Mean delivered vblanks | 6.916667 / 6.916667 | 6.783333 / 6.783333 |
| Render p50 FRT ticks | 19576 / 19522 | 19046 / 18906 |
| Render p95 FRT ticks | 23139 / 23142 | 23005 / 22021 |
| Audio underruns / invalid intervals | 0 / 0 | 0 / 0 |

Mean delivered interval drops 1.93% on this route. This is a small measured win,
not a general FPS promise. Native pixels outside the completion panel match
across all four office captures. Ares route and both framebuffer banks also
match outside that panel; emulator timing is not hardware evidence.

TV adaptive pilot: controls6.850000/6.808333, one candidate6.733333. The second
candidate capture contains Altered Beast's launch screen: excluded entirely.
The adaptive pilot is incomplete and does not establish a repeatable result.
Both scripts restored their previous game/menu.

Both rigs: S32X_20260603, coreSHA256
`da7694406c4268aedeb7d5789bf20eb5502c2eff45c1fdedb009f217709b9d9a`.
Release build and 13 host targets pass. The gate deliberately retains the
original path in the same binary. Full subpass timer gating overflowed RAM by
16 bytes; it was narrowed to the two hot probes before any measurement.

Native captures, manifests, excluded capture and decoded results are under
`wall-probes-2026-11-19/`.
