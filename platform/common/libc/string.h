// SPDX-License-Identifier: Apache-2.0
#ifndef ACCEL_LIBC_STRING_H
#define ACCEL_LIBC_STRING_H
#include <stddef.h>

void *memcpy(void *restrict dst, const void *restrict src, size_t n);
void *memset(void *dst, int c, size_t n);
int memcmp(const void *a, const void *b, size_t n);

#endif
