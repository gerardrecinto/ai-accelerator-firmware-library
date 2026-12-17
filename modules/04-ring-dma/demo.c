// SPDX-License-Identifier: Apache-2.0
// Module 04 demo: the real comm-fw ring buffer and DMA model.
#include <stdio.h>
#include <string.h>
#include "accel/dma.h"
#include "accel/ringbuf.h"

int main(void)
{
    uint8_t store[8], in[5] = { 1, 2, 3, 4, 5 }, out[5];
    rb_t rb;
    rb_init(&rb, store, 8);
    printf("write 5: %d, used=%u free=%u\n", rb_write(&rb, in, 5), rb_used(&rb), rb_free(&rb));
    printf("write 5 again (no room): %d\n", rb_write(&rb, in, 5));
    rb_read(&rb, out, 5);
    printf("read 5, then write 5 (wraps): %d, head=%u tail=%u index=%u\n", rb_write(&rb, in, 5), rb.head,
           rb.tail, rb.head & 7);
    uint8_t dev[64], host[40];
    memset(host, 0xAB, sizeof host);
    dma_t d;
    dma_init(&d, 16);
    dma_to_device(&d, dev, sizeof dev, 8, host, sizeof host);
    printf("dma 40 bytes at 16 per tick: %u ticks, state=%d (DMA_DONE=%d)\n", dma_run(&d), d.state, DMA_DONE);
    dma_to_device(&d, dev, sizeof dev, 40, host, sizeof host);
    printf("dma that does not fit: state=%d (DMA_ERR_RANGE=%d)\n", d.state, DMA_ERR_RANGE);
    return 0;
}
