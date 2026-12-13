# Bus model calibration: from "did this pass get cheaper" to "did the player get a frame"

2026-12-13. Rig: `mister.office.local`, build-358, bench pose, split pinned,
pace bypassed. Screenshots in `bus-model-calibration-2026-12-13/`.

## What was wrong

The fork's `--bus-model` has two knobs that both slow everything down: a
per-access SDRAM cost (`cost=`, which stock ares omits entirely) and a
contention strength (`bus=`/`fb=`, the queueing approximation). They were
fitted one at a time:

1. `bus=4.1,fb=4.5` was fitted to the contention probe's arm deltas, each
   expressed as a percent of the park arm.
2. `cost=1.35` was then fitted to the park arm's absolute tick count.

Percent-of-park cancels absolute error, so step 1 could not see that it had
already doubled the frame. Stacking step 2 on top double-charged every SDRAM
access. The result reproduced every relative delta and missed delivered frame
rate by 33%:

| recipe | primary half | frame period | fps |
|---|---|---|---|
| stock ares | 15650 | 23915 | 7.52 |
| `cost=1.35` alone | 23002 | 33128 | 5.43 |
| `bus=4.1,fb=4.5,...,cost=1.35` | 36900 | 45627+ | 3.69 |
| **MiSTer** | **27212** | **36488** | **4.93** |

Scene 4, FRT ticks, HUD cost subtracted. `cost=1.35` alone landing on 23002 is
not a coincidence: it was fitted to the park arm, and 22998 is the park arm.

## The arbiter bug underneath it

The queueing term charges each access `hold x (the other CPU's recent bus
duty)`, and it closed only the *running* CPU's duty window. A CPU that stops
touching the bus stops calling `arbitrate()`, so its window never closed and
its last duty stood forever.

The park arm -- the one arm with no cross-CPU render at all -- was therefore
the arm with the error (+9.4%), while the real arm was exact. `rollBusEpoch()`
now ages both sides, so a parked partner decays to duty 0.

## Why the two knobs were not separately identifiable

Even parked, the secondary still decodes audio, and the hardware's park number
already contains whatever that costs. So the park arm is not a contention-free
reference, and `cost` fitted to it silently absorbed the audio-side
contention -- which the contention term then charged a second time.

Fixing this needs both knobs moved together. The joint fit:

    bus=3.5,fb=3.85,queue=1,epoch=4000,cost=0.78

## Where it lands

Contention probe, primary half in FRT ticks (`tools/bus_calibration.py arms`):

| arm | model | MiSTer | err | vs park | hardware wants |
|---|---|---|---|---|---|
| park | 23203 | 22998 | +0.9% | 0.0% | 0.0% |
| fb | 25681 | 26103 | -1.6% | +10.7% | +13.5% |
| sdram | 27562 | 28149 | -2.1% | +18.8% | +22.4% |
| real | 27751 | 27206 | +2.0% | +19.6% | +18.3% |

Whole frame (`tools/bus_calibration.py frame`):

| | scene 4 model | scene 4 MiSTer | scene 2 model | scene 2 MiSTer |
|---|---|---|---|---|
| fps | 5.02 | 4.93 | 9.98 | 9.48 |
| frame period | 35824 | 36488 | 18008 | 18970 |
| primary half H | 27711 | 27212 | 13745 | 15324 |
| secondary half S | 31718 | 30411 | 13049 | 13927 |
| barrier wait ID | 4668 | 4318 | 355 | 2 |
| wall pass W | 24929 | 23448 | 7897 | 7964 |

Delivered frame rate within 1.8% on scene 4 and 5.3% on scene 2, against 52%
and 27% optimistic for stock ares. The structural ordering is right in both: scene
4 is secondary-bound with a real barrier wait, scene 2 is primary-bound with
none.

Two anchors agree independently. The park arm's 22998 plus its measured +18.3%
real-arm delta predicts 27206; a direct `hw_read` of the same pose read 27212.

## What is still off, and the named suspect

The wall pass is priced to -0.8% (scene 2) and +6.3% (scene 4). Ceiling and
carpet are not: scene 2's primary half is 10% light, and scene 2 is the scene
where those two passes are 40% of the half rather than 14%. They paint every
pixel of their span, so they are framebuffer-write-bound, and the first place
to look is the FB write cost stock ares charges (`internalStep(4)`), not the
contention term fitted here.

The secondary half runs 4-7% heavy in both scenes. Stock ares has the same
imbalance (S/H 1.205 against hardware's 1.118), so this predates the bus model
and is a separate question -- Speex, `amb_pump`, or the cache purge.

## Re-running it

    tools/bus_calibration.py arms           # the four contention-probe arms
    tools/bus_calibration.py frame --scene 4
    make hw-read SCENE=4                    # re-take the anchors

The anchors live in `tools/bus_calibration.py` next to the code that uses
them, and the recipe is `baseline.HW_BUS_MODEL`, reached as `--bus-model hw`.
Anything that changes what a frame does invalidates both: re-take, re-fit.
