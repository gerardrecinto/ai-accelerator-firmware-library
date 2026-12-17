// SPDX-License-Identifier: Apache-2.0
// EXERCISE 01. Four jobs. Run: modules/check.sh 01
#include <stdint.h>
#include <stdlib.h>
#include "../api.h"

/* JOB 1: this returns a pointer to a variable that dies when the function returns.
 * Make it return storage that is still valid for the caller, and give each caller its own. */
int *make_counter(void)
{
    int value = 0;
    return &value;
}

void free_counter(int *c)
{
    (void)c; /* TODO: release what make_counter gave out */
}

/* JOB 2: implement with a lookup table of function pointers, no if/else chain on the result. */
op_fn lookup_op(char symbol)
{
    (void)symbol;
    return 0; /* TODO */
}

/* JOB 3: use a union, not a cast like *(uint32_t *)&f (that breaks strict aliasing). */
uint32_t float_to_bits(float f)
{
    (void)f;
    return 0; /* TODO */
}

/* JOB 4 lives in wire.h: the header must be exactly 7 bytes on the wire. */
