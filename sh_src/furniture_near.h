#ifndef FURNITURE_NEAR_H
#define FURNITURE_NEAR_H

#include "chair3d.h"
#include "raycast.h"

#define FURNITURE_NEAR_DEPTH FX(0.08)

/* Maximize the existing fixed-point depth expression over a box's X/Z
 * bounds. The X and Z extrema of the rotated box can come from different
 * corners, so the result can only overestimate the farthest depth. */
static inline fx_t furniture_depth_upper(const cbox_t *box, fx_t height,
        fx_t offset_x, fx_t offset_y, fx_t fc, fx_t fs,
        fx_t plane_x, fx_t plane_y, fx_t inv_det) {
    int16_t lo[3], hi[3];
    cbox_bounds(box, lo, hi);
    fx_t x0 = ((int32_t)lo[0] * height) >> 8;
    fx_t x1 = ((int32_t)hi[0] * height) >> 8;
    fx_t z0 = ((int32_t)lo[2] * height) >> 8;
    fx_t z1 = ((int32_t)hi[2] * height) >> 8;

    /* The sign of the determinant decides which way each intermediate
     * must move to maximize the final depth. Follow the original product
     * floors, including the negation after multiplying by fs. */
    int maximize_x = (plane_y < 0) == (inv_det >= 0);
    int maximize_y = (plane_x >= 0) == (inv_det >= 0);
    fx_t rotated_x = FX_MUL((fc >= 0) == maximize_x ? x1 : x0, fc)
                   + FX_MUL((fs >= 0) == maximize_x ? z1 : z0, fs);
    fx_t rotated_y = -FX_MUL((fs < 0) == maximize_y ? x1 : x0, fs)
                   + FX_MUL((fc >= 0) == maximize_y ? z1 : z0, fc);
    fx_t numerator = -FX_MUL(plane_y, offset_x + rotated_x)
                     + FX_MUL(plane_x, offset_y + rotated_y);
    return FX_MUL(inv_det, numerator);
}

#endif
