// SPDX-License-Identifier: Apache-2.0
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "api.h"
static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
int main(void)
{
    uint8_t *s = malloc(16); /* exact size: ASan sees any overrun */
    xrb_t rb;
    uint8_t in[7], out[7];
    CHECK(xrb_init(&rb, s, 12) == -1);
    CHECK(xrb_init(&rb, s, 16) == 0);
    CHECK(xrb_used(&rb) == 0 && xrb_free(&rb) == 16);
    for (int round = 0; round < 40; round++) {
        for (int i = 0; i < 7; i++) in[i] = (uint8_t)(round * 7 + i);
        CHECK(xrb_write(&rb, in, 7));
        CHECK(xrb_read(&rb, out, 7));
        CHECK(memcmp(in, out, 7) == 0);
    }
    uint8_t big[17] = { 0 };
    CHECK(!xrb_write(&rb, big, 17));          /* never fits */
    CHECK(xrb_write(&rb, big, 16));
    CHECK(!xrb_write(&rb, big, 1));           /* full */
    CHECK(xrb_free(&rb) == 0);
    CHECK(xrb_read(&rb, big, 16) && !xrb_read(&rb, big, 1));
    rb.head = rb.tail = 0xFFFFFFFCu;          /* counters about to wrap at 2^32 */
    CHECK(xrb_write(&rb, in, 6) && xrb_used(&rb) == 6);
    CHECK(xrb_read(&rb, out, 6) && memcmp(in, out, 6) == 0);
    CHECK(dma_ticks(40, 16) == 3 && dma_ticks(32, 16) == 2 && dma_ticks(0, 16) == 0 && dma_ticks(1, 64) == 1);
    free(s);
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
