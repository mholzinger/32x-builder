# Community sprites: put your own standee in the Backrooms

Any transparent PNG can become a free-standing cardboard-style standee,
placeable in maps and rendered by the engine with real distance fog and
occlusion. Bake it in the browser, save it to your own copy of the game, and
your copy's CI hands you back a ROM with your art in it.

**Where it ships, and why that is your repo.** Sprites and maps work
differently here, and it is worth two paragraphs.

A map is just a file. Send it to me and it drops into the shared game
alongside everyone else's.

A sprite is a claim on the console's palette. The 32X holds a fixed number of
sprite palette blocks, and every sprite takes one for good. That is a hard
ceiling in the hardware, not a policy I can relax, and a shared ROM full of
everybody's sprites runs out after a handful of people. So sprites live in
**your** copy of the game, where the whole budget is yours and nobody is
rationing it. Maps come to me. Sprites stay with you.

Which is the better deal anyway: no review, no waiting on me, and you can
spend the entire palette on one drawing if you want to.

## The easy way: the hosted editor

1. Open the [map editor](https://backrooms-32x-project.fly.dev/) and find
   **Add a sprite** in the sidebar.
2. Pick an image (PNG with transparency works best), name it
   (`a-z 0-9 _`, 2–16 chars), and choose the **mount** — this is the big
   decision:
   - **Free-standing (standee)** — stands on the floor facing the camera,
     players collide with it. The neanderthal is one. For props, figures,
     furniture.
   - **Wall decal** — painted flat onto a wall face, foreshortens with the
     wall, mounts at any height. The electrical outlet is one. For posters,
     signs, stains, fixtures.

   Set its world size (1.0 = floor to ceiling), and for wall decals the
   height on the wall. Hit **Bake sprite** — the preview is pixel-exact
   through the real 32X palette.
3. **Place in this map** arms it as a decal: standees drop on an open
   cell, wall decals mount on a wall *edge*. Then **▶ Walk** the map and
   judge your import in first person — before it even ships.
4. **Save to my copy & build** (signed in with GitHub) forks the game to your
   account if you have not already, commits your sprite, and your fork's CI
   builds you a ROM with it in. The message links both your repo and the
   running build. Or **Bundle (.h + registry)** downloads the two files to add
   to a checkout by hand.

**First time?** GitHub switches Actions off on brand-new forks until you say
otherwise, so your first save commits fine but builds nothing. Open the
**Actions** tab on your fork once and click the green button. After that every
save builds.

**What you inherit.** Your fork starts as a copy of this repo, so it comes with
whatever palette blocks are already spent here, and the editor tells you how
many are free at bake time. They are yours to reclaim: delete sprites you do
not want from your fork's `registry.json` and the blocks come back.

Your sprite compiles into `backrooms-community.32x`. The flagship
`backrooms.32x` carries first-party assets only. See the tier table in the
[README](README.md).

## The CLI way

```sh
# a free-standing standee (like the neanderthal):
python3 tools/bake_sprite.py --id traffic_cone --src cone.png \
        --height 0.55 --author yourname
# a wall decal (like the outlet), centred 60% up the wall:
python3 tools/bake_sprite.py --id warning_sign --src sign.png \
        --mount wall --height 0.3 --z 0.6 --author yourname
make        # regenerates sprite_defs.h; the sprite is now placeable
```

One command writes `sh_src/spr_<id>_tex.h` and registers the sprite in
`registry.json` (both `assets.sprites` and `decals.kinds`). Commit those two
files to your own fork.

## What the bake does (and its limits)

- Crops to your image's transparent bounding box, then scales DOWN to the
  texel budget for its mount: a standee gets ≤64×96 (about 4 KB), a wall decal
  ≤224×384 (about 26 KB). Wall decals get the bigger share because fine grain
  is what they're usually made of — a stippled tear baked at 89 texels wide
  averages its speckle into a smooth smudge, which is mangling your art, not
  shrinking it.
- Reduces your image to up to **7 of its own colors** (median-cut, like a
  small-palette GIF), so your art keeps its hues — greens stay green. Each
  sprite gets its own slot block in the console's palette; about 14 color
  sprites fit, which is comfortably above the engine's other limits.
  Strong distinct colors survive best; subtle gradients merge.
- **Hi-res close-up (optional, standees only)**: bakes a second texture at
  double resolution that the engine swaps in within 3 cells — the same LOD
  trick the neanderthal uses. About 5× the ROM cost, so save it for hero
  pieces (`--hi` on the CLI, the checkbox in the editor).
- The standee renders as a camera-facing billboard with distance fog, is
  solid to walk into, and fully participates in the engine's occlusion.

## Rules of thumb

- Strong silhouette + clear midtones survive 16 shades; subtle color
  gradients won't.
- Your copy, your call on what belongs in it. Nobody reviews a sprite in your
  own fork.
- Kind numbers are assigned automatically. In your own fork nothing races
  them.
