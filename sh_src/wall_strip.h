#ifndef WALL_STRIP_H
#define WALL_STRIP_H

#include <stdint.h>

/* Four 0..4 texels per aligned word. Multiplication by detail (0..8)
 * produces 0..32 per byte, so adjacent lanes never carry. A +2 shade
 * only occurs at detail 8. At shade 14, (texel + 2) >> 2 gives
 * exactly 0 for 0..1 and 1 for 2..4. Saturated shade 15 is handled as a flat fill. */
static inline void wall_expand_strip(uint8_t *dst, const uint8_t *src, int height,
                                     int shade, unsigned detail) {
    typedef uint32_t word __attribute__((__may_alias__));
    const word *in = (const word *)src;
    word *out = (word *)dst;
    uint32_t base = (1u + shade) * 0x01010101u;
    if (shade == 14 && detail == 8) {
        for (int i = 0; i < height / 4; ++i)
            out[i] = base + (((in[i] + 0x02020202u) >> 2) & 0x01010101u);
    } else {
        for (int i = 0; i < height / 4; ++i)
            out[i] = base + (((in[i] * detail) >> 4) & 0x03030303u);
    }
}

#endif
