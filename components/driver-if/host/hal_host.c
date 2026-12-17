// SPDX-License-Identifier: Apache-2.0
#include "accel_hal.h"
#include <stdio.h>
#include <stdlib.h>

static hal_irq_handler_t g_handler;
static void *g_ctx;

static int quiet(void)
{
    static int q = -1;
    if (q < 0)
        q = getenv("ACCEL_QUIET") != NULL;
    return q;
}

void hal_puts(const char *s) { if (!quiet()) fputs(s, stdout); }
void hal_put_u32(uint32_t v) { if (!quiet()) printf("%u", (unsigned)v); }
void hal_put_hex(uint32_t v) { if (!quiet()) printf("0x%08x", (unsigned)v); }
void hal_irq_set_handler(hal_irq_handler_t fn, void *ctx) { g_handler = fn; g_ctx = ctx; }
void hal_irq_pend(void) { if (g_handler) g_handler(g_ctx); }
uint32_t hal_irq_save(void) { return 0; }
void hal_irq_restore(uint32_t s) { (void)s; }
void hal_exit(int code) { fflush(stdout); exit(code); }
