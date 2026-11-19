#include "dispatch_profile.h"
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d\n",__LINE__);exit(1);}}while(0)
int main(void) {
    dispatch_profile_reset();
    CHECK(prof_dispatch_version==DISPATCH_PROFILE_VERSION&&!prof_dispatch_active);
    /* ACK completed before the primary reached its barrier: subtracting
     * 200 from 10000 would invent a 9800-tick queue delay. */
    dispatch_profile_record(0,10000,200,0,0);
    CHECK(prof_dispatch_stats[0].censored==1&&prof_dispatch_stats[0].nonwork_sum==0);
    dispatch_profile_record(0,1500,1200,200,1);
    CHECK(prof_dispatch_stats[0].nonwork_sum==300&&prof_dispatch_stats[0].nonwork_histogram[3]==1);
    dispatch_profile_record(0,5,10,1,1); /* <=8 ticks quantization tolerance */
    CHECK(prof_dispatch_stats[0].nonwork_histogram[0]==1);
    dispatch_profile_record(0,5,100,1,1);
    dispatch_profile_record(0,65000,100,1,1);
    CHECK(prof_dispatch_stats[0].invalid==2);
    const unsigned edges[]={0,15,16,63,64,255,256,511,512,999,1000,1999,2000,3999,4000,5000};
    for(unsigned i=0;i<16;i++)dispatch_profile_record(1,(uint16_t)(100+edges[i]),100,1,1);
    for(unsigned i=0;i<8;i++)CHECK(prof_dispatch_stats[1].nonwork_histogram[i]==2);
    CHECK(prof_dispatch_stats[1].calls==16&&prof_dispatch_stats[1].waited==16);
    puts("dispatch censoring, interval checks and histogram boundaries pass");
    return 0;
}
