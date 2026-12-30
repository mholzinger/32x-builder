/* cc -std=c11 -O2 tools/test_wall_strip.c -o /tmp/wall-strip && /tmp/wall-strip */
#include <stdio.h>
#include <string.h>
#include "../sh_src/wall_strip.h"
#include "../sh_src/wall_tex.h"
#include "../sh_src/wall_tex_hi.h"
#include "../sh_src/partition_tex.h"

static int check_texture(const uint8_t *tex, size_t count) {
    for (size_t i = 0; i < count; ++i)
        if (tex[i] > 4) return 0;
    return 1;
}

int main(void) {
    if (!check_texture((const uint8_t *)wall_tex, sizeof wall_tex) ||
        !check_texture((const uint8_t *)wall_tex_hi, sizeof wall_tex_hi) ||
        !check_texture((const uint8_t *)partition_tex, sizeof partition_tex)) {
        fputs("wall texture outside the five-level palette\n", stderr);
        return 1;
    }
    _Alignas(4) uint8_t src[64], dst[72];
    for (int pattern = 0; pattern < 625; ++pattern) {
        int n = pattern;
        for (int i = 0; i < 4; ++i) {
            src[i] = n % 5;
            n /= 5;
        }
        for (int i = 4; i < 64; ++i) src[i] = (src[i-4] + 1) % 5;
        for (int h = 16; h <= 64; h *= 4)
        for (int shade = 0; shade < 16; ++shade)
        for (int detail = 0; detail <= 8; ++detail) {
            memset(dst, 0x55, sizeof dst);
            if (detail < 4 || shade == 15)
                memset(dst + 4, 1 + shade, h);
            else
                wall_expand_strip(dst + 4, src, h, shade, detail);
            for (int i = -4; i < 68; ++i) {
                int expected = 0x55;
                if (i >= 0 && i < h) {
                    expected = 1 + shade + ((src[i] * detail) >> 4);
                    if (expected > 16) expected = 16;
                }
                if (dst[i+4] != expected) {
                    fprintf(stderr, "pattern %d h %d shade %d detail %d at %d\n",
                            pattern, h, shade, detail, i);
                    return 1;
                }
            }
        }
    }
    puts("180000 wall strip cases match scalar shading");
    return 0;
}
