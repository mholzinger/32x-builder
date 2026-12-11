#include "autoplay_bench.h"
#include <stddef.h>
volatile uint32_t autoplay_header[20];
/* ROM-patchable seed, pad count, pre-roll steps, then 128 big-endian joypads. */
__attribute__((used)) const volatile uint8_t autoplay_rom[272] = {
    'A','U','T','O','P','A','D','1', 1,0x23,0x45,0x67, 0,128,0,0
};
static volatile uint8_t *trace;
static uint32_t pending_hash;
static volatile uint8_t *slot(void) {
    return trace+(autoplay_header[2]%AUTO_N)*AUTO_REC_SIZE;
}
static void put16(volatile uint8_t *p,uint16_t v){p[0]=v>>8;p[1]=v;}
static void put32(volatile uint8_t *p,uint32_t v){put16(p,v>>16);put16(p+2,v);}
static uint16_t get16(volatile uint8_t *p){return ((uint16_t)p[0]<<8)|p[1];}
void autoplay_reset(unsigned mode) {
    for(unsigned i=0;i<20;i++)autoplay_header[i]=0;
    autoplay_header[0]=4;autoplay_header[13]=0xffffffffu;autoplay_header[1]=mode;
    autoplay_header[3]=2166136261u;autoplay_header[8]=AUTO_N;
    uint32_t seed=0;for(unsigned i=8;i<12;i++)seed=(seed<<8)|autoplay_rom[i];
    autoplay_header[7]=seed;
    autoplay_header[12]=((uint16_t)autoplay_rom[14]<<8)|autoplay_rom[15];trace=0;
}
uint32_t autoplay_seed(uint32_t normal) {
    if(!autoplay_header[1])return normal;
    uint32_t n=autoplay_header[4]++;
    return autoplay_header[7]+n*0x9e3779b9u;
}
void autoplay_begin(volatile uint8_t *storage,uint16_t underruns) {
    if(autoplay_header[11])return;
    trace=storage;
    for(unsigned i=0;i<AUTO_N*AUTO_REC_SIZE;i++)trace[i]=0;
    autoplay_header[10]=underruns;autoplay_header[11]=1;
}
int autoplay_done(void) {
    return autoplay_header[1]!=3 && autoplay_header[2]>=autoplay_header[12]+AUTO_N;
}
uint16_t autoplay_input(uint16_t bot) {
    if(autoplay_header[1]!=2)return bot;
    unsigned i=autoplay_header[2];
    if(i<autoplay_header[12])return bot;
    i-=autoplay_header[12];
    if(i>=AUTO_N)return 0;
    return ((uint16_t)autoplay_rom[16+i*2]<<8)|autoplay_rom[17+i*2];
}
void autoplay_open(uint16_t pad,uint32_t seed,int32_t x,int32_t y,
                   uint8_t angle,uint8_t eye,uint8_t resolution,uint8_t phase) {
    volatile uint8_t *p=slot();for(unsigned i=0;i<AUTO_REC_SIZE;i++)p[i]=0;
    put32(p,seed);put32(p+4,(uint32_t)x);put32(p+8,(uint32_t)y);put16(p+12,pad);
    p[24]=angle;p[25]=eye;p[26]=resolution;p[27]=phase&15;
    uint32_t hash=autoplay_header[3];
    for(unsigned i=0;i<14;i++)hash=(hash^p[i])*16777619u;
    for(unsigned i=24;i<28;i++)hash=(hash^p[i])*16777619u;
    put32(p+28,hash);pending_hash=hash;autoplay_header[6]=1;
}
void autoplay_render(uint16_t ticks,uint16_t vbl_span,uint16_t wall,uint16_t carpet) {
    volatile uint8_t *p=slot();p[27]|=AUTO_RENDERED;
    /* >=20 vblanks may span a 16-bit Phi/128 FRT wrap. Never score an alias. */
    if(vbl_span>=20){p[27]|=AUTO_INVALID;autoplay_header[5]++;}
    put16(p+14,ticks);put16(p+18,wall);put16(p+20,carpet);
}
void autoplay_close(uint16_t vbl_span,uint16_t underruns) {
    if(!autoplay_header[6])return;
    volatile uint8_t *p=slot();put16(p+16,vbl_span);put16(p+22,underruns);
    uint16_t missed=(uint16_t)(underruns-autoplay_header[10]);
    if(missed) {
        autoplay_header[13]=autoplay_header[2];
        autoplay_header[14]=((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];
    }
    autoplay_header[9]+=missed;
    autoplay_header[10]=underruns;autoplay_header[3]=pending_hash;
    autoplay_header[6]=0;autoplay_header[2]++;
}
uint16_t autoplay_percentile(unsigned offset,unsigned percentile) {
    uint16_t samples[AUTO_N];unsigned n=0,count=autoplay_header[2];
    unsigned first=count>AUTO_N?count-AUTO_N:0;
    for(unsigned i=first;i<count;i++) {
        volatile uint8_t *p=trace+(i%AUTO_N)*AUTO_REC_SIZE;
        if(i<8 || !(p[27]&AUTO_RENDERED) || (offset==14 && (p[27]&AUTO_INVALID)))continue;
        uint16_t v=get16(p+offset);unsigned j=n++;
        while(j && samples[j-1]>v){samples[j]=samples[j-1];j--;}
        samples[j]=v;
    }
    if(!n)return 0;
    unsigned rank=(n*percentile+99)/100;if(!rank)rank=1;
    return samples[rank-1];
}

unsigned autoplay_bucket(unsigned bucket) {
    unsigned count=autoplay_header[2],n=0;
    unsigned first=count>AUTO_N?count-AUTO_N:0;
    for(unsigned i=first;i<count;i++) {
        volatile uint8_t *p=trace+(i%AUTO_N)*AUTO_REC_SIZE;
        if(i<8 || !(p[27]&AUTO_RENDERED))continue;
        unsigned v=get16(p+16);
        if(v==bucket || (bucket==16 && v>=16))n++;
    }
    return n;
}

void autoplay_final(uint32_t seed,int32_t x,int32_t y,uint8_t angle,
                    uint8_t eye,uint8_t resolution,uint8_t phase) {
    autoplay_header[15]=(uint32_t)x;autoplay_header[16]=(uint32_t)y;
    autoplay_header[17]=seed;
    autoplay_header[18]=((uint32_t)angle<<24)|((uint32_t)eye<<16)|((uint32_t)resolution<<8)|phase;
    uint32_t hash=autoplay_header[3];
    for(unsigned i=15;i<19;i++)for(int shift=24;shift>=0;shift-=8)
        hash=(hash^((autoplay_header[i]>>shift)&255u))*16777619u;
    autoplay_header[3]=hash;autoplay_header[19]=1; /* publish frozen endpoint last */
}
