// SPDX-License-Identifier: Apache-2.0
// EXERCISE 02. Run: modules/check.sh 02
#include "../api.h"

uint32_t reg_get_field(uint32_t reg, unsigned shift, uint32_t mask)
{
    (void)reg; (void)shift; (void)mask;
    return 0; /* TODO: shift first, then mask */
}

uint32_t reg_set_field(uint32_t reg, unsigned shift, uint32_t mask, uint32_t val)
{
    (void)reg; (void)shift; (void)mask; (void)val;
    return 0; /* TODO: clear the field, then OR in the new value cut to the mask */
}

int popcount32(uint32_t x)
{
    (void)x;
    return 0; /* TODO: Kernighan: x &= x - 1 clears the lowest set bit */
}

int is_pow2(uint32_t x)
{
    (void)x;
    return 0; /* TODO: one expression, careful with 0 */
}

/* BUG HUNT: this returns the wrong thing. Find out why before you change it. */
uint32_t status_err_code(uint32_t status)
{
    return (status & 0xFF) >> 8;
}

void mmio_update(volatile uint32_t *reg, uint32_t mask, uint32_t val)
{
    (void)reg; (void)mask; (void)val;
    /* TODO: read, clear the mask bits, OR in val & mask, write once */
}
