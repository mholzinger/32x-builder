#include <stdio.h>
#include <string.h>
#include "../sh_src/packed_span.h"

int main(void) {
    enum { width = 320, guard = 8 };
    _Alignas(4) uint8_t actual[width + 2 * guard];
    uint8_t expected[sizeof actual];
    for (int left = 0; left <= width; ++left) {
        for (int right = -1; right <= width; ++right) {
            uint8_t even = (uint8_t)(left + right);
            uint8_t odd = (uint8_t)~even;
            memset(actual, 0x55, sizeof actual);
            memset(expected, 0x55, sizeof expected);
            for (int x = left; x < right; ++x)
                expected[guard + x] = (x & 1) ? odd : even;
            fill_dither_span(actual + guard, left, right, even, odd);
            if (memcmp(actual, expected, sizeof actual)) {
                fprintf(stderr, "span mismatch [%d,%d)\n", left, right);
                return 1;
            }
            /* Furniture uses the same writer with one solid palette index. */
            memset(actual, 0x55, sizeof actual);
            memset(expected, 0x55, sizeof expected);
            if (right > left)
                memset(expected + guard + left, 42, (size_t)(right - left));
            fill_dither_span(actual + guard, left, right, 42, 42);
            if (memcmp(actual, expected, sizeof actual)) {
                fprintf(stderr, "solid mismatch [%d,%d)\n", left, right);
                return 1;
            }
        }
    }
    puts("packed spans match scalar fills at all 320-pixel row boundaries");
    return 0;
}
