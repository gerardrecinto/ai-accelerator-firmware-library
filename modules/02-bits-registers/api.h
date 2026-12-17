// SPDX-License-Identifier: Apache-2.0
#ifndef M02_API_H
#define M02_API_H
#include <stdint.h>
uint32_t reg_get_field(uint32_t reg, unsigned shift, uint32_t mask);
uint32_t reg_set_field(uint32_t reg, unsigned shift, uint32_t mask, uint32_t val);
int popcount32(uint32_t x);              /* no __builtin_popcount: do it by hand */
int is_pow2(uint32_t x);                 /* 0 is not a power of two */
uint32_t status_err_code(uint32_t status); /* ERR_CODE lives in bits [15:8] of STATUS */
void mmio_update(volatile uint32_t *reg, uint32_t mask, uint32_t val); /* touch only mask bits */
#endif
