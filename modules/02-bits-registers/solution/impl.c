// SPDX-License-Identifier: Apache-2.0
#include "../api.h"

uint32_t reg_get_field(uint32_t reg, unsigned shift, uint32_t mask) { return (reg >> shift) & mask; }

uint32_t reg_set_field(uint32_t reg, unsigned shift, uint32_t mask, uint32_t val)
{
    return (reg & ~(mask << shift)) | ((val & mask) << shift);
}

int popcount32(uint32_t x)
{
    int n = 0;
    while (x) {
        x &= x - 1;
        n++;
    }
    return n;
}

int is_pow2(uint32_t x) { return x != 0 && (x & (x - 1)) == 0; }

uint32_t status_err_code(uint32_t status) { return (status >> 8) & 0xFF; /* shift, then mask */ }

void mmio_update(volatile uint32_t *reg, uint32_t mask, uint32_t val)
{
    uint32_t v = *reg;
    v = (v & ~mask) | (val & mask);
    *reg = v;
}
