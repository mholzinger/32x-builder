# Exact carpet stride DIVU experiment — 2026-11-18

Candidate: replace the two software signed `/320` operations per retained
carpet row with magnitude DIVU and sign restoration (`raycast.c`,
`carpet_stride.h`). Disassembly of the measured baseline confirms libgcc
`__sdivsi3` calls at these sites, with a 32-step DIV1 implementation.
The fixed geometry and all rounding remain exact; no resolution changes.
Diagnostic byte33 selects the candidate, default OFF. Existing flags remain OFF
except the established shipping bytes28/30. Each generated A/B pair differs
only at byte33. `FLOORDV1` advertises the expanded 34-byte diagnostic block.

The host oracle checks every signed-32-bit quotient boundary and its two
neighbors in each direction, extrema, zero, and one million deterministic random
inputs against native C `/320`. Clang with UndefinedBehaviorSanitizer passes.
The existing ten host checks pass. A separate GCC attempt used an unavailable
binary path and is not counted as validation.

Five emulator pairs (four standing-height walking scenes plus genuine crouch)
run 1,200 frames using the existing warm8/sample64 fixed-scene benchmark, FULL,
fixed split160, pacing off and active audio. Both arms have solo movement OFF.
Every compared geometry window (bank0, rows70–223) is byte-identical.
The raw frozen means and distributions are archived in `carpet-stride-2026-11-18/`.
Emulator R/V100: corridor 9420/500 → 9419/500; room 10092/500 → 10092/500;
standing-height crawl 17731/767 → 17732/767; partitions 13409/600 → 13409/600;
genuine crouch 16370/700 → 16372/700. No modeled improvement.

Initial MiSTer room A–B–B–A (the same paired ROM, fresh loads, 28-second settle):

| Arm/take | G | R | Vblank mean | W | L | Live carpet ticks |
|---|---:|---:|---:|---:|---:|---:|
| A0 | 2502 | 19466 | 8.03 | 7114 | 0 | 3788 |
| B1 | 2502 | 19442 | 8.11 | 7110 | 0 | 3859 |
| B2 | 2503 | 19482 | 8.09 | 7113 | 0 | 3854 |
| A3 | 2500 | 19445 | 8.03 | 7099 | 0 | 3803 |

This is a measured tie/slight delivery loss, not a win. Do not enable it.
The candidate may save the libgcc loop but pays magnitude/sign/protocol and
register-pressure costs. That explanation is a hypothesis, not separately
measured attribution. Hardware runs for the other scenes are in progress and
will be appended as a separate measurement record.

Confidence: high for equivalence and absence of a room delivery improvement;
limited for other hardware scenes until their sweep completes. Falsify by
repeating one-byte A/B and finding a repeatable lower vblank boundary. Sub-10%
tick movement alone does not qualify. This candidate is retained OFF to prevent
repeating this apparently attractive but unsuccessful substitution.

Reproduce with `make carpet-stride-test` and an explicit `MARSDEV` release build;
`tools/gameplay_benchmark_ab.py --experiment carpet-stride --motion` generates
pairs. Use `--crouch --scene 3` for genuine crouched walking. The compressed
measured inputs include ROMs, exact symbols, full SDRAM and DRAM dumps; do not
read them using addresses from a newer build. Native hardware PNGs are decoded
with `tools/read_native_benchmark.py` (carpet is a live sample, G/R/V/W/L are
frozen means). Absolute emulator/hardware numbers are never interchangeable.
