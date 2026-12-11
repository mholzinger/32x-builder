#ifndef DISPATCH_PROFILE_H
#define DISPATCH_PROFILE_H
#include <stdint.h>
#define DISPATCH_PROFILE_VERSION 2
/* Primary-clock observations. A command already ACKed at the barrier is
 * censored: its observation time is NOT its true round trip. */
typedef struct {
    uint32_t calls, waited, censored, invalid;
    uint32_t observation_sum, wait_sum, nonwork_sum;
    uint32_t observation_max, wait_max, nonwork_max;
    uint32_t nonwork_histogram[8];
} dispatch_profile_t;
extern volatile dispatch_profile_t prof_dispatch_stats[2];
extern volatile uint32_t prof_dispatch_version;
extern volatile uint8_t prof_dispatch_active;
/* Existing benchmark's frozen 64-frame means: G,R,V*100,W,L,C,N,scene. */
extern volatile uint32_t prof_benchmark_values[8];
extern volatile uint16_t prof_bench_render_samples[64];
extern volatile uint16_t prof_bench_vblank_samples[64];
void dispatch_profile_reset(void);
void dispatch_profile_record(unsigned phase, uint16_t observed,
    uint16_t slave_work, uint16_t barrier_wait, int waited);
#endif
