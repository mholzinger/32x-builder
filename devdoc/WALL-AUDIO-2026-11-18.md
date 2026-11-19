# Bounded wall-column audio checkpoints — 2026-11-18

Motivation: the solo-movement hardware sweep found >100 cumulative PWM underruns
in the dense partition view after 28 seconds. `s_main.c` services audio before
walls, then runs the entire secondary wall pass without a checkpoint. The
primary wall pass measures approximately22,700 ticks in that view, already
longer than a 64ms PWM buffer. The secondary's exact longest interval was not
independently captured; this is a falsifiable starvation hypothesis.

Implementation: `raycast_draw_walls` takes an explicit `audio_checkpoints`
argument. The primary passes zero. The secondary passes diagnostic byte34.
Before every fourth completed quad group (16 screen columns), call the existing
`amb_pump`; all geometry state stays live and drawing resumes at the same column.
There are no new PCM buffers, decoder gates, intermediate command acknowledgments,
or mixer arithmetic changes. Each checkpoint runs before a new quad's DIVU
work. This is a bounded number of columns, **not a hard time/deadline guarantee**.
A pathological single column or another long pass can still starve audio.

`WALLPWM1` advertises the 35-byte configuration. Byte34 defaults OFF. The
experiment generator's `--with-solo-movement` enables byte32 in BOTH arms;
byte33 (unsuccessful carpet experiment) stays OFF. Wall pairs differ only at
byte34. No default, viewport, texture detail or row/column sampling changes.

All eleven host checks pass, including 4,096 real-mixer equivalence fixtures
and signed carpet arithmetic with UBSan. Five 1,200-frame emulator pairs cover
four standing-height walking scenes plus genuine crouch. The bank0 geometry
window, rows70–223, is identical in every pair; sampled underruns are zero in
both arms. That emulator result does not reproduce the hardware's starvation.
Frozen mean R/V100 (A→B): corridor9412/500→9421/500; room9680/500→9686/500;
standing-height crawl17149/700→17149/700; partitions12799/600→12820/600;
genuine crouch16223/700→16223/700. Modeled vblank delivery is unchanged.

The measured-input archive contains exact ROM pairs, symbols, SDRAM/DRAM dumps,
and the source patch from `38e5319`. JSON includes raw per-frame samples and
censor-aware dispatch statistics. Reproduce with:

```sh
python3 tools/gameplay_benchmark_ab.py ROM.32x --experiment wall-audio \
  --with-solo-movement --motion --output-dir /tmp/wall-pairs
```

Use `--crouch --scene 3` for genuine crouched walking. Native hardware results
will be appended after the exclusive rig sweep finishes. No promotion or
performance/audio-health claim is justified before those measurements. Compare
wall checkpoints within THIS binary; previous source layouts are not controls.
