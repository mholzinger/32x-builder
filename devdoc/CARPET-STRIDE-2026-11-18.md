# Exact carpet stride DIVU experiment — 2026-11-18

Candidate: replace the two software signed `/320` operations per retained
carpet row with magnitude DIVU and sign restoration (`raycast.c`,
`carpet_stride.h`). Disassembly of the measured baseline confirms libgcc
`__sdivsi3` calls at these sites, with a 32-step DIV1 implementation.
The fixed geometry and all rounding remain exact; no resolution changes.
Diagnostic byte 33 selects the candidate, default OFF. Existing flags remain OFF
except the established shipping bytes 28/30. Each generated A/B pair differs
only at byte 33. `FLOORDV1` advertises the expanded 34-byte diagnostic block.

The host oracle checks every signed-32-bit quotient boundary and its two
neighbors in each direction, extrema, zero, and one million deterministic random
inputs against native C `/320`. Clang with UndefinedBehaviorSanitizer passes.
The existing ten host checks pass. 
Five emulator pairs (four standing-height walking scenes plus genuine crouch)
run 1,200 frames using the existing warm 8/sample 64 fixed-scene benchmark, FULL,
fixed split 160, pacing off and active audio. Both arms have solo movement OFF.
Every compared geometry window (bank 0, rows 70–223) is byte-identical.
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
measured attribution. The complete hardware sweep below closes the candidate.

Confidence: high for equivalence and absence of a room delivery improvement;
limited for dynamic gameplay and unmeasured tail distributions. Falsify by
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

## Complete MiSTer A–B–B–A sweep

The exact same source binary and one-byte pairs were loaded fresh for every
capture, FULL/fixed-split/pacing-off/audio-on, 28-second settle. Both arms keep
solo mixing and wall checkpoints OFF. These are the existing warm 8/sample 64
benchmark means. Live carpet and AU are snapshots, not frozen-window averages.

| Scene | Arm/take | G | R | V | W | L | Live carpet | AU |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| room | 0-t 0 | 2502 | 19466 | 8.03 | 7114 | 0 | 3788 | 0 |
| room | 1-t 1 | 2502 | 19442 | 8.11 | 7110 | 0 | 3859 | 0 |
| room | 1-t 2 | 2503 | 19482 | 8.09 | 7113 | 0 | 3854 | 0 |
| room | 0-t 3 | 2500 | 19445 | 8.03 | 7099 | 0 | 3803 | 0 |
| corridor | 0-t 0 | 770 | 20450 | 8.36 | 12129 | 728 | 2751 | 0 |
| corridor | 1-t 1 | 771 | 20507 | 8.36 | 12131 | 729 | 2806 | 0 |
| corridor | 1-t 2 | 770 | 20505 | 8.36 | 12131 | 729 | 2807 | 0 |
| corridor | 0-t 3 | 770 | 20449 | 8.36 | 12129 | 729 | 2751 | 0 |
| crawl | 0-t 0 | 2157 | 29113 | 11.50 | 6834 | 0 | 6698 | 0 |
| crawl | 1-t 1 | 2159 | 29205 | 11.50 | 6856 | 0 | 6757 | 0 |
| crawl | 1-t 2 | 2152 | 29503 | 11.50 | 6855 | 0 | 6748 | 0 |
| crawl | 0-t 3 | 2152 | 29444 | 11.50 | 6858 | 0 | 6694 | 0 |
| partitions | 0-t 0 | 713 | 38344 | 14.39 | 22774 | 0 | 1881 | 106 |
| partitions | 1-t 1 | 714 | 38367 | 14.50 | 22724 | 0 | 1935 | 111 |
| partitions | 1-t 2 | 713 | 38464 | 14.61 | 22699 | 0 | 1925 | 113 |
| partitions | 0-t 3 | 713 | 38335 | 14.38 | 22785 | 0 | 1889 | 108 |

No scene shows a repeatable delivery improvement. Candidate remains OFF;
reject this substitution for promotion. All four scene/repeat geometry hashes
match within rows 70–183. Dense-partition audio underruns exist in both arms;
this experiment does not fix them. Native PNGs, exact decoded JSON and the
sweep script are saved under the hardware subdirectory. The reader is exact
pixel matching against the two project fonts, not approximate OCR.
