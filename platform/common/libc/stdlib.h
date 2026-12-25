// SPDX-License-Identifier: Apache-2.0
#ifndef ACCEL_LIBC_STDLIB_H
#define ACCEL_LIBC_STDLIB_H
#include <stddef.h>

void *malloc(size_t n);
void *calloc(size_t count, size_t size);
void free(void *p);

#endif
