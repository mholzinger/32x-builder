# Secondary pass order: measured null, default remains off

The primary keeps clear → ceiling → carpet → walls. Diagnostic byte 36 reverses
only the secondary ceiling/carpet order, with audio checkpoints retained. These
passes paint disjoint floor/ceiling rows. The hypothesis was less simultaneous
pressure on the shared memory buses; hardware does not show a useful win.

Both pairs use one executable with exactly byte 36 changed. BALANCED (effective
mode 7), solo movement mixer on, timed wall audio on, metrics off, pacing off.
A fixed 128-input replay has route hash 1496895023; first eight steps are warmup.
Office tests pin split 160; TV tests use adaptive ownership. Compare within each
device only. Both are S32X_20260603, core SHA256
`da7694406c4268aedeb7d5789bf20eb5502c2eff45c1fdedb009f217709b9d9a`.

| Device / split | Original order, two fresh loads | Reordered, two fresh loads |
| --- | --- | --- |
| Office / 160, mean delivered vblanks | 6.908333 / 6.908333 | 6.908333 / 6.908333 |
| TV / adaptive, mean delivered vblanks | 6.808333 / 6.833333 | 6.808333 / 6.808333 |

All captures: p50 7, p95 8 vblanks, zero underruns, zero invalid intervals.
Fixed-split maximum 9 in all runs. Adaptive original maxima 8/9, reordered 8/9.
Small render tick differences overlap repeat variation; no promotion.

Pixels outside the terminal panel (x8..311, y72..183) match across all four
captures on each device. Ares moving-replay and four fixed-scene framebuffer
comparisons also passed before hardware testing; those are correctness checks,
not hardware performance evidence. Route verification is not a full world or
pixel checksum. Both units restored to their prior game/menu afterward.

The benchmark now supports BALANCED, adaptive splitting and optional pacing.
Its recorded quality field now records the effective forced mode instead of
the unused nominal shared setting. Replay refuses a quality mismatch. Normal
gameplay settings are unchanged. Release build and all 13 host targets pass.

Native captures, manifests and decoded results: `render-schedule-2026-11-19/`.
