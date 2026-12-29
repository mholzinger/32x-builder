/* Wall-decal left/right orientation.
 *
 * The wall overlay in raycast.c walks a decal's texture column along +X (a
 * wall whose plane is Y) or +Y (plane is X), always. The viewer's screen-right
 * only runs that same way from ONE side of the plane, so a decal viewed from
 * the other side used to land reversed. decal_t.flip reverses u for the two
 * faces that need it.
 *
 * This test rebuilds the engine's camera and the overlay's otx mapping in
 * host floats and asserts, for all four faces, that texture column 0 lands on
 * the viewer's LEFT. It then re-runs with flip forced off to show the two
 * faces that regress, so the guard cannot be quietly deleted.
 *
 *   cc -std=c11 -Wall -Wextra -Werror -o /tmp/decal-orient tools/test_decal_orient.c -lm
 */
#include <stdio.h>
#include <string.h>
#include <math.h>

#define PLANE_SCALE 0.66       /* raycast.c: planeX = -dirY*0.66, planeY = dirX*0.66 */
#define TEX_W       64         /* any width; only the ordering matters */
#define DHW         0.5        /* decal half-width in world units */

/* registry.json "facing": 0=E(+X) 64=S(+Y) 128=W(-X) 192=N(-Y) */
enum { FACING_E = 0, FACING_S = 64, FACING_W = 128, FACING_N = 192 };

/* raycast.c decal_flip_facing() */
static int flip_for(int facing) { return (facing == FACING_E || facing == FACING_N); }

/* One probe: cast the ray for screen column fraction camX and return the
 * texture column the overlay would sample. axis 1 = plane is Y (spans X). */
static int otx_at(int axis, double plane_c, double along_c,
                  double px, double py, double dirx, double diry,
                  double camX, int flip)
{
    double planex = -diry * PLANE_SCALE, planey = dirx * PLANE_SCALE;
    double rdx = dirx + planex * camX,   rdy = diry + planey * camX;
    double along;
    if (axis) {                                  /* plane y = plane_c, spans X */
        double t = (plane_c - py) / rdy;
        along = (px + t * rdx) - (along_c - DHW);
    } else {                                     /* plane x = plane_c, spans Y */
        double t = (plane_c - px) / rdx;
        along = (py + t * rdy) - (along_c - DHW);
    }
    int otx = (int)(along * TEX_W / (2.0 * DHW));
    if (otx < 0) otx = 0;
    else if (otx >= TEX_W) otx = TEX_W - 1;
    if (flip) otx = TEX_W - 1 - otx;
    return otx;
}

struct face { const char *name; int facing; int axis; double dirx, diry, offx, offy; };

/* Viewer stands 1.5 cells out on the decal's open side, looking at the wall. */
static const struct face FACES[4] = {
    /* name  facing     axis  dir            offset to the open side */
    { "S",   FACING_S,   1,   0.0, -1.0,     0.0,  1.5 },   /* faces +Y, viewer north of it looking -Y */
    { "N",   FACING_N,   1,   0.0,  1.0,     0.0, -1.5 },   /* faces -Y */
    { "W",   FACING_W,   0,   1.0,  0.0,    -1.5,  0.0 },   /* faces -X, viewer west looking +X */
    { "E",   FACING_E,   0,  -1.0,  0.0,     1.5,  0.0 },   /* faces +X */
};

static int run(int honour_flip, const char *label)
{
    const double PLANE = 10.0, ALONG = 6.0;   /* decal at (6.0, 10.0)-ish */
    int bad = 0;
    printf("  %s\n", label);
    for (int i = 0; i < 4; i++) {
        const struct face *f = &FACES[i];
        double px = (f->axis ? ALONG : PLANE) + f->offx;
        double py = (f->axis ? PLANE : ALONG) + f->offy;
        int flip = honour_flip ? flip_for(f->facing) : 0;
        int l = otx_at(f->axis, PLANE, ALONG, px, py, f->dirx, f->diry, -0.25, flip);
        int r = otx_at(f->axis, PLANE, ALONG, px, py, f->dirx, f->diry, +0.25, flip);
        int ok = (l < r);                      /* column 0 must be on the LEFT */
        printf("    face=%s axis=%d flip=%d  screen-left u=%2d  screen-right u=%2d  %s\n",
               f->name, f->axis, flip, l, r, ok ? "reads forward" : "READS MIRRORED");
        if (!ok) bad++;
    }
    return bad;
}

int main(void)
{
    printf("wall-decal orientation\n");
    int bad_fixed = run(1, "with decal_t.flip (shipping):");
    int bad_naive = run(0, "with flip forced off (the old behaviour):");

    printf("\n");
    if (bad_fixed != 0) {
        printf("FAIL: %d face(s) still render mirrored with the flip applied\n", bad_fixed);
        return 1;
    }
    if (bad_naive != 2) {
        printf("FAIL: expected exactly 2 mirrored faces without the flip, got %d\n"
               "      (the camera or the otx mapping changed: re-derive the rule)\n", bad_naive);
        return 1;
    }
    printf("PASS: all 4 faces read forward; without the flip exactly E and N regress\n");
    return 0;
}
