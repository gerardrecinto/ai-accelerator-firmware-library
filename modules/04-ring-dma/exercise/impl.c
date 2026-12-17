// SPDX-License-Identifier: Apache-2.0
// EXERCISE 04. Run: modules/check.sh 04
// Rules: head and tail only ever count up. The slot is (counter & (size - 1)).
// used = head - tail. Do not store a "full" flag.
#include <string.h>
#include "../api.h"

int xrb_init(xrb_t *rb, uint8_t *storage, uint32_t size)
{
    (void)rb; (void)storage; (void)size;
    return -1; /* TODO: reject sizes that are not a power of two */
}

uint32_t xrb_used(const xrb_t *rb) { (void)rb; return 0; /* TODO */ }
uint32_t xrb_free(const xrb_t *rb) { (void)rb; return 0; /* TODO */ }

int xrb_write(xrb_t *rb, const void *data, uint32_t len)
{
    (void)rb; (void)data; (void)len;
    return 0;
    /* TODO: 1) refuse if len > free  2) copy in at most two memcpy calls (end of buffer, then start)
     * 3) only then advance head. Careful: how many bytes fit before the end? */
}

int xrb_read(xrb_t *rb, void *out, uint32_t len)
{
    (void)rb; (void)out; (void)len;
    return 0; /* TODO: mirror of write */
}

uint32_t dma_ticks(uint32_t len, uint32_t chunk)
{
    (void)len; (void)chunk;
    return 0; /* TODO: round up without floating point */
}
