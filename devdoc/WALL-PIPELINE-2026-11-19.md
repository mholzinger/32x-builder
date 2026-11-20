# SH-2 wall-loop delay-slot scheduling

The existing four-pixel byte-store kernel ends with ADD(pointer), DT(count),
BF(loop). The candidate schedules DT, BF/S(loop), ADD(pointer), using the delayed
branch's slot for useful work. ADD preserves T and executes on both branch
outcomes. Every iteration advances the pointer exactly four rows and tex_pos
exactly four samples; the scalar tail and baseboard see the same final state.
No sampling, color, texture, geometry, unroll size or code-size change.

The patch tool recognizes all four seven-instruction pixel bodies, DT opcode
and exact backward branch target. It refuses ambiguous or unknown kernels.
Reference and candidate occupy identical addresses, differing only in six bytes
(three instruction words), avoiding the layout confound. It round-trips exactly.
The tool can generate either arm in that exact executable. The normal source
keeps the reference ordering unless hardware establishes a useful gain.

Completed validation:

* All 14 host targets pass, including patch round-trip, bad target and ambiguity
  refusal tests. Release link fits without changing the memory map.
* RAM text is44444 bytes in both versions. Reversing those six bytes makes the
  entire RAM text byte-identical to the preceding reference build.
* BALANCED adaptive paced128-step replay: route hash1496895023 and both
  exposed framebuffer banks match.
* Corridor, room, crawl and partitions: fixed-scene geometry matches outside
  the benchmark captions, with at least one completed bank in each arm.
* Ares recompiler render ticks tie; this is not hardware performance evidence.

Office MiSTer, BALANCED adaptive paced standing replay, A/B/B/A:
reference mean6.750000/6.791667 vblanks; candidate6.783333/6.808333.
P50 render ticks reference18935/18881, candidate18855/18899: overlap. Zero
underruns and invalid intervals, route hash1496895023 throughout. No repeatable
frame benefit; candidate average is slightly slower (~0.37%). Not promoted.
Fully crouched40, paced adaptive BALANCED, A/B/B/A: reference means6.275/6.275;
candidate6.275/6.258333. Render p50 reference16909/16904, candidate16943/16913.
The tiny delivered difference does not establish a repeatable gain. All four
routes verify hash706387380, with zero underruns and invalid intervals. The
original kernel remains the gameplay default. No speed claim follows from the
instruction scheduling argument alone.

Both sweeps use the office rig and S32X_20260603, SHA256
`da7694406c4268aedeb7d5789bf20eb5502c2eff45c1fdedb009f217709b9d9a`.
The final source keeps the proven timer/audio defaults from b6f7e98. These
crouched reference runs also validate that combination with actual40-high eye
position and moving inputs. Ares crouched route and both exposed banks match.

`wall-pipeline-2026-11-19/analyze.py` reconstructs each ROM from the archived
base and trace, verifies exact hashes and the six-byte difference, then decodes
all native captures. Both profiles reproduce successfully. The base ZIP and
standing/crouch traces preserve the exact measured input and executable.

Two C experiments were abandoned before scoring: directional masks grew the
RAM renderer past its bound by256 bytes; a conditional fixed-shift rewrite by
512 bytes (464 with a per-step config read). Those are link failures, not
measured speed regressions. Neither rewrite is retained. The wall-coverage
scan gate passed correctness checks but was deferred without hardware scoring;
it is not retained either.
