// SPDX-License-Identifier: Apache-2.0
/* Simulated DMA engine: copies a fixed number of bytes per tick and
 * bounds-checks the device side. This is a software model, not a real DMA. */
#ifndef ACCEL_DMA_H
#define ACCEL_DMA_H
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum { DMA_IDLE = 0, DMA_BUSY, DMA_DONE, DMA_ERR_RANGE, DMA_ERR_BUS } dma_state_t;

typedef struct {
    uint8_t *dst;
    const uint8_t *src;
    uint32_t len;
    uint32_t moved;
    uint32_t chunk; /* bytes per tick */
    dma_state_t state;
    int inject_bus_error; /* test hook: next tick fails */
} dma_t;

void dma_init(dma_t *d, uint32_t chunk);
/* copy host -> device memory; device side checked against dev_size */
int dma_to_device(dma_t *d, uint8_t *dev_mem, uint32_t dev_size, uint32_t dev_off,
                  const void *host, uint32_t len);
int dma_from_device(dma_t *d, void *host, const uint8_t *dev_mem, uint32_t dev_size,
                    uint32_t dev_off, uint32_t len);
void dma_tick(dma_t *d);
/* run ticks until the transfer finishes; returns tick count, state in d->state */
uint32_t dma_run(dma_t *d);

#ifdef __cplusplus
}
#endif
#endif
