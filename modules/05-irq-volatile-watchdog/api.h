// SPDX-License-Identifier: Apache-2.0
#ifndef M05_API_H
#define M05_API_H
#include <stdint.h>
void irq_install(void);        /* arrange for irq_handler() to run after about 100 ms */
int wait_for_irq(void);        /* returns 1 when the "interrupt" has fired */
typedef struct { uint32_t reload, count; int armed; } wdt_t;
void wdt_arm(wdt_t *w, uint32_t reload);   /* start counting down from reload */
void wdt_kick(wdt_t *w);                   /* reload the counter */
int wdt_tick(wdt_t *w);                    /* one tick; returns 1 on the tick the counter reaches 0 (expiry) */
#endif
