// SPDX-License-Identifier: Apache-2.0
#include <stdint.h>
#include <stdlib.h>
#include "../api.h"

int *make_counter(void)
{
    return calloc(1, sizeof(int)); /* heap: outlives the call, one per caller */
}

void free_counter(int *c) { free(c); }

static int add(int a, int b) { return a + b; }
static int sub(int a, int b) { return a - b; }
static int mul(int a, int b) { return a * b; }

op_fn lookup_op(char symbol)
{
    static const struct { char sym; op_fn fn; } table[] = { { '+', add }, { '-', sub }, { '*', mul } };
    for (unsigned i = 0; i < sizeof table / sizeof table[0]; i++)
        if (table[i].sym == symbol)
            return table[i].fn;
    return NULL;
}

uint32_t float_to_bits(float f)
{
    union { float f; uint32_t u; } x = { .f = f };
    return x.u;
}
