#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
static uint32_t divu_u32(uint32_t n, uint32_t d) { return n/d; }
#include "carpet_stride.h"
static void check(int32_t n) {
    if (carpet_stride_div(n) != n/320) { fprintf(stderr,"mismatch %d\n",n); exit(1); }
}
int main(void) {
    check(INT32_MIN); check(INT32_MAX); check(0);
    /* Every quotient boundary in the signed 32-bit domain, plus neighbors. */
    for (int64_t n=((int64_t)INT32_MIN/320)*320; n<=INT32_MAX; n+=320)
        for(int d=-2;d<=2;d++) if(n+d>=INT32_MIN && n+d<=INT32_MAX) check((int32_t)(n+d));
    uint32_t state=1;
    for(unsigned i=0;i<1000000;i++){state=state*1664525u+1013904223u;check((int32_t)state);}
    puts("signed carpet stride: full-range quotient boundaries and 1M random inputs pass");
}
