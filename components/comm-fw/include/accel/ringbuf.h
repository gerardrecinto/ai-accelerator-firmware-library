// SPDX-License-Identifier: Apache-2.0
/* Single-producer single-consumer byte ring buffer.
 * Size must be a power of two so free-running counters stay correct
 * when they wrap at 2^32. */
#ifndef ACCEL_RINGBUF_H
#define ACCEL_RINGBUF_H
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t *buf;
    uint32_t size; /* power of two */
    uint32_t head; /* write counter, free running */
    uint32_t tail; /* read counter, free running */
} rb_t;

/* 0 on success, -1 if size is not a power of two or buf is NULL */
int rb_init(rb_t *rb, uint8_t *storage, uint32_t size);
uint32_t rb_used(const rb_t *rb);
uint32_t rb_free(const rb_t *rb);
/* all or nothing: returns 1 if len bytes were queued, 0 if there was no room */
int rb_write(rb_t *rb, const void *data, uint32_t len);
/* all or nothing: returns 1 if len bytes were read, 0 if fewer are queued */
int rb_read(rb_t *rb, void *out, uint32_t len);

#ifdef __cplusplus
}
#endif
#endif
