# Wall timing probe overhead

Diagnostic byte 37 skips only the per-ray DDA and main wall-emission FRT
register reads. The shader, DDA, detail, sampling, output writes, overlay/LUT
timers, pass timers, adaptive balancing and audio clocks retain their behavior.
Disabled subpass totals become zero. Default now skips these two unused subpass probes after the later-route
validation below. Pass timers remain available. No resolution reduction.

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

## Office adaptive repeat

The office-only C/D/D/C sweep retains BALANCED, solo1, wall-audio2 and pacing
off, changing byte37 only. Mean delivered intervals are6.866667/6.850000
for controls and6.733333/6.841667 for candidates. All route hashes match
1496895023, with zero underruns and invalid intervals. Average improvement is
about1.03%; repeat variation is material, so the fixed-split1.93% must not be
quoted as a universal gameplay gain. See `office-adaptive/results.json`.

## Later map, adaptive and paced

Office A/B/B/A, skip512 and capture128, effective BALANCED mode7, adaptive
ownership, pacing on, same executable and byte37 only. Verified route
hash3946825624, two maps reached. Mean delivered intervals: controls
7.796875/7.789063; candidates7.648438/7.648438. This is about1.85% less mean
frame time. Native p50 moves8→7, while p95 remains9 and maximum10; the median
bucket change is not a14% FPS gain. All four runs have zero underruns and
invalid intervals. Source defaults now skip these probes.

The normal build also enables the previously verified exact solo movement mixer
and elapsed-time wall audio service (bytes32=1,34=2); these were held enabled in
all timer comparisons, so their benefit is not included in the1.85% figure.
Their independent audio results are in `AUTOPLAY-HARDWARE-2026-11-19.md`.

Ares fixed scenes (corridor, room, crawl, partitions) retain identical geometry
outside the captions. Later adaptive replay changes4/2 exposed pixels between
the two banks, all at x159 near y65..71: ownership-sensitive boundary rounding,
not pixel identity. Route and effective quality agree. Native data and inputs
are archived under `later-paced/`.
