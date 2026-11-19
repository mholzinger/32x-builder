#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "autoplay_bench.h"
static uint8_t arena[4098];
static void begin(unsigned mode){for(unsigned i=0;i<sizeof arena;i++)arena[i]=0xa5;autoplay_reset(mode);autoplay_begin(arena+1,65534);}
static void step(unsigned i,unsigned noisy){
    autoplay_open((uint16_t)i,0x1234567,65536+(int32_t)i,-(int32_t)i,3,40,0,0);
    autoplay_render((uint16_t)(100+i+noisy),i==10?20:2,20,30);
    autoplay_close((uint16_t)(2+(i&1)),(uint16_t)(65534+i));
}
int main(void){
    autoplay_reset(0);assert(autoplay_seed(42)==42);
    begin(1);assert(autoplay_seed(0)==0x1234567);assert(autoplay_seed(0)==0x1234567u+0x9e3779b9u);
    for(unsigned i=0;i<128;i++)step(i,0);
    assert(autoplay_done());assert(autoplay_header[2]==128);assert(autoplay_header[5]==1);
    assert(autoplay_header[9]==127);assert(autoplay_header[13]==127);assert(autoplay_header[14]==0x1234567);assert(arena[0]==0xa5 && arena[4097]==0xa5);
    assert(autoplay_bucket(2)==60 && autoplay_bucket(3)==60 && autoplay_bucket(16)==0);
    autoplay_final(0x1234567,500,-20,4,40,0,0);assert(autoplay_header[19]==1);
    uint32_t hash=autoplay_header[3];assert(autoplay_percentile(16,95)==3);
    autoplay_close(99,0);assert(autoplay_header[2]==128);
    begin(2);assert(autoplay_input(123)==0);
    for(unsigned i=0;i<128;i++)step(i,500);
    autoplay_final(0x1234567,500,-20,4,40,0,0);
    assert(autoplay_header[3]==hash); /* Timing costs must not alter route identity. */
    begin(3);for(unsigned i=0;i<300;i++)step(i,0);
    assert(!autoplay_done());assert(autoplay_header[2]==300);
    assert(arena[0]==0xa5 && arena[4097]==0xa5);
    puts("autoplay: frozen/rolling trace, timing-independent route hash, wrap, interval guard and bounds pass");
}
