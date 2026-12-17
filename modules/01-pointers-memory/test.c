// SPDX-License-Identifier: Apache-2.0
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "api.h"

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

int main(void)
{
    /* 1: a counter that must outlive the function that made it */
    int *c = make_counter();
    CHECK(c != NULL);
    if (c) {
        CHECK(*c == 0);
        (*c)++;
        int *d = make_counter();
        CHECK(*c == 1); /* a second counter must not share storage with the first */
        free_counter(c);
        free_counter(d);
    }
    /* 2: function pointer table */
    op_fn f = lookup_op('+');
    CHECK(f && f(3, 4) == 7);
    f = lookup_op('-');
    CHECK(f && f(3, 4) == -1);
    f = lookup_op('*');
    CHECK(f && f(3, 4) == 12);
    CHECK(lookup_op('?') == NULL);
    /* 3: union type pun */
    CHECK(float_to_bits(1.0f) == 0x3F800000u);
    CHECK(float_to_bits(-2.0f) == 0xC0000000u);
    /* 4: struct packing: a wire header must be exactly 7 bytes */
    CHECK(sizeof(wire_hdr_t) == 7);
    wire_hdr_t h = { 0x12, 0xDEADBEEFu, 0x0102 };
    uint8_t buf[7];
    memcpy(buf, &h, sizeof h);
    CHECK(buf[0] == 0x12);
    printf(fails ? "" : "all checks passed\n");
    return fails ? 1 : 0;
}
