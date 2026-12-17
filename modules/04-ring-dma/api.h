// SPDX-License-Identifier: Apache-2.0
#ifndef M04_API_H
#define M04_API_H
#include <stdint.h>
typedef struct { uint8_t *buf; uint32_t size, head, tail; } xrb_t;  /* head and tail are free-running */
int xrb_init(xrb_t *rb, uint8_t *storage, uint32_t size);  /* size must be a power of two: -1 if not */
uint32_t xrb_used(const xrb_t *rb);
uint32_t xrb_free(const xrb_t *rb);
int xrb_write(xrb_t *rb, const void *data, uint32_t len); /* all or nothing, 1 = ok */
int xrb_read(xrb_t *rb, void *out, uint32_t len);          /* all or nothing, 1 = ok */
uint32_t dma_ticks(uint32_t len, uint32_t chunk);          /* ticks a DMA needs: len in chunks, rounded up */
#endif
