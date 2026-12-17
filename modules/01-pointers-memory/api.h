// SPDX-License-Identifier: Apache-2.0
#ifndef M01_API_H
#define M01_API_H
#include <stdint.h>
typedef int (*op_fn)(int, int);
int *make_counter(void);          /* returns storage holding 0 that outlives the call */
void free_counter(int *c);
op_fn lookup_op(char symbol);     /* '+', '-', '*' ; NULL for anything else */
uint32_t float_to_bits(float f);  /* the IEEE-754 bit pattern, using a union */

#include "wire.h" /* from exercise/ or solution/ */
#endif
