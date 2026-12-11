#ifndef AUTOPLAY_BENCH_H
#define AUTOPLAY_BENCH_H
#include <stdint.h>
#define AUTO_N 128u
#define AUTO_REC_SIZE 32u
#define AUTO_RENDERED 128u
#define AUTO_INVALID 64u
/* Header: version,mode,completed,route_hash,maps,invalid,pending,base_seed,
 * capacity,underruns,last_au,started,skip_steps,last_error_step,last_error_seed,final_x,final_y,final_seed,final_pose,frozen. Published completed count is written last. */
extern volatile uint32_t autoplay_header[20];
extern const volatile uint8_t autoplay_rom[272];
void autoplay_reset(unsigned mode);
uint32_t autoplay_seed(uint32_t normal);
void autoplay_begin(volatile uint8_t *storage, uint16_t underruns);
int autoplay_done(void);
uint16_t autoplay_input(uint16_t bot);
void autoplay_open(uint16_t pad,uint32_t seed,int32_t x,int32_t y,
                   uint8_t angle,uint8_t eye,uint8_t resolution,uint8_t phase);
void autoplay_render(uint16_t ticks,uint16_t vbl_span,uint16_t wall,uint16_t carpet);
void autoplay_close(uint16_t vbl_span,uint16_t underruns);
void autoplay_final(uint32_t seed,int32_t x,int32_t y,uint8_t angle,
                    uint8_t eye,uint8_t resolution,uint8_t phase);
unsigned autoplay_bucket(unsigned bucket);
uint16_t autoplay_percentile(unsigned offset,unsigned percentile);
#endif
