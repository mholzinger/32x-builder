#ifndef CARPET_STRIDE_H
#define CARPET_STRIDE_H
#include <stdint.h>
/* C signed division truncates toward zero. Unsigned magnitude also handles
 * INT32_MIN without negating it in signed arithmetic. Caller supplies divu_u32. */
static inline int32_t carpet_stride_div(int32_t value) {
    uint32_t magnitude = value < 0 ? 0u - (uint32_t)value : (uint32_t)value;
    int32_t quotient = (int32_t)divu_u32(magnitude, 320u);
    return value < 0 ? -quotient : quotient;
}
#endif
