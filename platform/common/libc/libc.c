// SPDX-License-Identifier: Apache-2.0
/* The six C library functions the firmware uses, for a target that has no C
 * library installed. The Cortex-M3 build uses newlib-nano instead. */
#include <stdint.h>
#include "stdlib.h"
#include "string.h"

#ifndef ACCEL_LIBC_HOST_TEST
extern uint8_t _heap_start[], _heap_end[]; /* from the linker script */
#endif

void *memcpy(void *restrict dst, const void *restrict src, size_t n)
{
    uint8_t *d = dst;
    const uint8_t *s = src;
    while (n--)
        *d++ = *s++;
    return dst;
}

void *memset(void *dst, int c, size_t n)
{
    uint8_t *d = dst;
    while (n--)
        *d++ = (uint8_t)c;
    return dst;
}

int memcmp(const void *a, const void *b, size_t n)
{
    const uint8_t *x = a, *y = b;
    for (; n; n--, x++, y++)
        if (*x != *y)
            return *x - *y;
    return 0;
}

/* Hands out memory from low to high. It gets memory back only when every block
 * was freed, which fits this firmware: open the device, run jobs, close it. */
static size_t g_used, g_blocks;

void *malloc(size_t n)
{
    size_t left = (size_t)(_heap_end - _heap_start) - g_used;
    if (n > left || ((n + 7) & ~(size_t)7) > left)
        return NULL;
    void *p = _heap_start + g_used;
    g_used += (n + 7) & ~(size_t)7;
    g_blocks++;
    return p;
}

void *calloc(size_t count, size_t size)
{
    if (size && count > SIZE_MAX / size)
        return NULL;
    void *p = malloc(count * size);
    return p ? memset(p, 0, count * size) : NULL;
}

void free(void *p)
{
    if (p && --g_blocks == 0)
        g_used = 0;
}
