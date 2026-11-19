#include "dispatch_profile.h"
#include <stddef.h>
_Static_assert(sizeof(dispatch_profile_t)==72,"dispatch dump ABI version 1");
_Static_assert(offsetof(dispatch_profile_t,nonwork_histogram)==40,"dispatch histogram ABI");
volatile dispatch_profile_t prof_dispatch_stats[2];
volatile uint32_t prof_dispatch_version;
volatile uint8_t prof_dispatch_active;
volatile uint32_t prof_benchmark_values[8];
volatile uint16_t prof_bench_render_samples[64];
volatile uint16_t prof_bench_vblank_samples[64];
void dispatch_profile_reset(void) {
    prof_dispatch_active=0;
    prof_dispatch_stats[0]=(dispatch_profile_t){0};
    prof_dispatch_stats[1]=(dispatch_profile_t){0};
    for(unsigned i=0;i<8;i++)prof_benchmark_values[i]=0;
    for(unsigned i=0;i<64;i++){prof_bench_render_samples[i]=0;prof_bench_vblank_samples[i]=0;}
    prof_dispatch_version=DISPATCH_PROFILE_VERSION;
}
void dispatch_profile_record(unsigned phase,uint16_t observed,
    uint16_t slave_work,uint16_t barrier_wait,int waited) {
    if(phase>=2)return;
    volatile dispatch_profile_t *p=&prof_dispatch_stats[phase];
    p->calls++;
    p->observation_sum+=observed;
    if(observed>p->observation_max)p->observation_max=observed;
    if(!waited) { p->censored++;return; }
    p->waited++;
    p->wait_sum+=barrier_wait;
    if(barrier_wait>p->wait_max)p->wait_max=barrier_wait;
    /* Timed intervals, never absolute timestamps from different CPUs.
     * Reject near-wrap samples and inconsistent clocks rather than turning
     * unsigned subtraction into a plausible huge dispatch delay. */
    if(observed>=60000u||slave_work>=60000u||
       (uint32_t)observed+8u<slave_work) {p->invalid++;return;}
    uint32_t gap=observed>=slave_work?(uint32_t)(observed-slave_work):0;
    p->nonwork_sum+=gap;
    if(gap>p->nonwork_max)p->nonwork_max=gap;
    unsigned bucket=gap<16?0:gap<64?1:gap<256?2:gap<512?3:
                    gap<1000?4:gap<2000?5:gap<4000?6:7;
    p->nonwork_histogram[bucket]++;
}
