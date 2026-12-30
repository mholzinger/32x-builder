#ifndef PACKED_SPAN_H
#define PACKED_SPAN_H

#include <stdint.h>

/* Fill [left,right) on a four-byte aligned, indexed framebuffer row.
 * Keep dither phase anchored to screen x even when a facet is clipped.
 * Empty and inverted spans occur on rows outside the projected quad. */
static inline void fill_dither_span(uint8_t *row, int left, int right,
                                    uint8_t even, uint8_t odd) {
    typedef uint32_t span_word __attribute__((__may_alias__));
    if (left >= right) return;
    while (left & 3) {
        row[left] = (left & 1) ? odd : even;
        if (++left == right) return;
    }

    /* Specify memory order directly for both the SH-2 and host tests. */
    const union { uint8_t bytes[4]; uint32_t word; } pattern =
        { { even, odd, even, odd } };
    span_word *dst = (span_word *)(row + left);
    int count = right - left;
    while (count >= 16) {
        dst[0] = pattern.word;
        dst[1] = pattern.word;
        dst[2] = pattern.word;
        dst[3] = pattern.word;
        dst += 4;
        count -= 16;
    }
    while (count >= 4) {
        *dst++ = pattern.word;
        count -= 4;
    }
    for (int x = right - count; x < right; ++x)
        row[x] = (x & 1) ? odd : even;
}

#endif
