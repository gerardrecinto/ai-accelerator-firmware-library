// SPDX-License-Identifier: Apache-2.0
#include <stdio.h>
#include "api.h"
static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
int main(void)
{
    CHECK(reg_get_field(0x2100, 8, 0xFF) == 0x21);
    CHECK(reg_get_field(0xFFFFFFFFu, 4, 0xF) == 0xF);
    CHECK(reg_set_field(0, 8, 0xFF, 0x21) == 0x2100);
    CHECK(reg_set_field(0xFFFFFFFFu, 4, 0xF, 0) == 0xFFFFFF0Fu);
    CHECK(reg_set_field(0x2100, 8, 0xFF, 0x12) == 0x1200);   /* old bits must go */
    CHECK(reg_set_field(0, 0, 0x3, 0xFF) == 0x3);            /* value wider than the field is cut */
    CHECK(popcount32(0) == 0);
    CHECK(popcount32(0xFFFFFFFFu) == 32);
    CHECK(popcount32(0x80000001u) == 2);
    CHECK(is_pow2(1) && is_pow2(1u << 31) && is_pow2(64));
    CHECK(!is_pow2(0) && !is_pow2(6) && !is_pow2(0xFFFFFFFFu));
    CHECK(status_err_code(0x2108) == 0x21);
    CHECK(status_err_code(0xFFFF0008u) == 0x00);             /* bits above 15 are not the code */
    volatile uint32_t r = 0xF0F0;
    mmio_update(&r, 0x00FF, 0x0A);
    CHECK(r == 0xF00A);
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
