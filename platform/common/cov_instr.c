// SPDX-License-Identifier: Apache-2.0
/* Function-entry coverage for bare-metal firmware with no filesystem.
 *
 * Compile the code under test with -finstrument-functions. GCC then calls
 * __cyg_profile_func_enter() at every function entry. We count hits in a
 * small hash table in RAM and, at the end of the run, send the table over
 * the UART as CRC-protected frames. A host script rebuilds the report. */
#include "accel_hal.h"
#include "accel/frame.h"
#include <stdint.h>

#define COV_SLOTS 256u

typedef struct {
    uint32_t addr; /* function address with the Thumb bit cleared, 0 = empty */
    uint32_t hits;
} cov_slot_t;

static cov_slot_t g_cov[COV_SLOTS];
static uint32_t g_cov_overflow; /* entries that found no free slot */

#define NOINSTR __attribute__((no_instrument_function))

static NOINSTR void count(uint32_t addr)
{
    uint32_t i = ((addr >> 1) * 2654435761u) >> 24; /* top 8 bits of a multiplicative hash */
    for (uint32_t probe = 0; probe < COV_SLOTS; probe++, i = (i + 1) & (COV_SLOTS - 1)) {
        if (g_cov[i].addr == addr) {
            if (g_cov[i].hits != UINT32_MAX)
                g_cov[i].hits++;
            return;
        }
        if (g_cov[i].addr == 0) {
            g_cov[i].addr = addr;
            g_cov[i].hits = 1;
            return;
        }
    }
    g_cov_overflow++;
}

NOINSTR void __cyg_profile_func_enter(void *fn, void *call_site)
{
    (void)call_site;
    uint32_t irq = hal_irq_save(); /* interrupt handlers are counted in the same table */
    count((uint32_t)(uintptr_t)fn & ~1u);
    hal_irq_restore(irq);
}

NOINSTR void __cyg_profile_func_exit(void *fn, void *call_site)
{
    (void)fn;
    (void)call_site;
}

static NOINSTR void put_hex_bytes(const uint8_t *p, uint32_t n)
{
    static const char hexd[] = "0123456789abcdef";
    char two[3] = { 0, 0, 0 };
    for (uint32_t i = 0; i < n; i++) {
        two[0] = hexd[p[i] >> 4];
        two[1] = hexd[p[i] & 15];
        hal_puts(two);
    }
}

static NOINSTR void send_frame(uint8_t type, const uint8_t *payload, uint8_t len)
{
    uint8_t buf[FRAME_MAX_PAYLOAD + FRAME_OVERHEAD];
    uint32_t n = frame_encode(type, payload, len, buf, sizeof buf);
    hal_puts("COV:");
    put_hex_bytes(buf, n);
    hal_puts("\n");
}

/* type 0xC0: up to 30 entries, 6 bytes each (addr u32 LE, hits u16 LE).
 * type 0xC1: end marker (used slots u16, overflow u16, table size u16). */
NOINSTR void cov_export(void)
{
    uint8_t payload[FRAME_MAX_PAYLOAD];
    uint32_t used = 0, n = 0;
    for (uint32_t i = 0; i < COV_SLOTS; i++) {
        if (!g_cov[i].addr)
            continue;
        used++;
        uint32_t h = g_cov[i].hits > 0xFFFFu ? 0xFFFFu : g_cov[i].hits;
        uint8_t *e = payload + n * 6;
        e[0] = (uint8_t)g_cov[i].addr;
        e[1] = (uint8_t)(g_cov[i].addr >> 8);
        e[2] = (uint8_t)(g_cov[i].addr >> 16);
        e[3] = (uint8_t)(g_cov[i].addr >> 24);
        e[4] = (uint8_t)h;
        e[5] = (uint8_t)(h >> 8);
        if (++n == 30) {
            send_frame(0xC0, payload, (uint8_t)(n * 6));
            n = 0;
        }
    }
    if (n)
        send_frame(0xC0, payload, (uint8_t)(n * 6));
    uint8_t end[8] = { (uint8_t)used, (uint8_t)(used >> 8), (uint8_t)g_cov_overflow,
                       (uint8_t)(g_cov_overflow >> 8), (uint8_t)COV_SLOTS,
                       (uint8_t)(COV_SLOTS >> 8), 0, 0 };
    send_frame(0xC1, end, 6);
}

NOINSTR uint32_t cov_table_bytes(void) { return sizeof g_cov; }
