// SPDX-License-Identifier: Apache-2.0
#include <string.h>
#include "../api.h"

int xrb_init(xrb_t *rb, uint8_t *storage, uint32_t size)
{
    if (!rb || !storage || size == 0 || (size & (size - 1)))
        return -1;
    rb->buf = storage; rb->size = size; rb->head = rb->tail = 0;
    return 0;
}

uint32_t xrb_used(const xrb_t *rb) { return rb->head - rb->tail; }
uint32_t xrb_free(const xrb_t *rb) { return rb->size - xrb_used(rb); }

int xrb_write(xrb_t *rb, const void *data, uint32_t len)
{
    if (len > xrb_free(rb))
        return 0;
    uint32_t idx = rb->head & (rb->size - 1);
    uint32_t first = rb->size - idx;
    if (first > len)
        first = len;
    memcpy(rb->buf + idx, data, first);
    memcpy(rb->buf, (const uint8_t *)data + first, len - first);
    rb->head += len;
    return 1;
}

int xrb_read(xrb_t *rb, void *out, uint32_t len)
{
    if (len > xrb_used(rb))
        return 0;
    uint32_t idx = rb->tail & (rb->size - 1);
    uint32_t first = rb->size - idx;
    if (first > len)
        first = len;
    memcpy(out, rb->buf + idx, first);
    memcpy((uint8_t *)out + first, rb->buf, len - first);
    rb->tail += len;
    return 1;
}

uint32_t dma_ticks(uint32_t len, uint32_t chunk) { return (len + chunk - 1) / chunk; }
