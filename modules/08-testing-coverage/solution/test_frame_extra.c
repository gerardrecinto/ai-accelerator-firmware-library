// SPDX-License-Identifier: Apache-2.0
// SOLUTION 08: frame.c is the serial protocol that carries coverage off the device.
// Starter tests run. Add tests until line coverage of frame.c reaches 100%, then
// ask yourself which branches still never ran. Run: modules/check.sh 08
#include <stdio.h>
#include <string.h>
#include "accel/frame.h"

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

static frame_result_t feed_all(frame_dec_t *d, const uint8_t *b, uint32_t n)
{
    frame_result_t r = FRAME_NONE;
    for (uint32_t i = 0; i < n; i++)
        r = frame_dec_feed(d, b[i]);
    return r;
}

int main(void)
{
    uint8_t buf[300], p[4] = { 1, 2, 3, 4 };

    uint32_t n = frame_encode(0x10, p, 4, buf, sizeof buf);
    frame_dec_t d;
    frame_dec_init(&d);
    CHECK(feed_all(&d, buf, n) == FRAME_OK);

    n = frame_encode(0x10, p, 4, buf, sizeof buf);
    buf[3] ^= 1;
    frame_dec_init(&d);
    CHECK(feed_all(&d, buf, n) == FRAME_BAD_CRC);

    n = frame_encode(0x20, NULL, 0, buf, sizeof buf);          /* 1: empty payload skips FD_PAYLOAD */
    frame_dec_init(&d);
    CHECK(n == 5 && feed_all(&d, buf, n) == FRAME_OK && d.len == 0);

    uint8_t noisy[16] = { 0x00, 0x55, 0xAA };                  /* 2: junk before SOF */
    uint32_t m = frame_encode(0x30, p, 4, noisy + 3, sizeof noisy - 3);
    frame_dec_init(&d);
    CHECK(feed_all(&d, noisy, 3 + m) == FRAME_OK && d.type == 0x30);

    uint8_t two[32];                                           /* 3: back to back */
    uint32_t a = frame_encode(1, p, 2, two, sizeof two);
    uint32_t b = frame_encode(2, p, 3, two + a, sizeof two - a);
    frame_dec_init(&d);
    CHECK(feed_all(&d, two, a) == FRAME_OK && d.type == 1);
    CHECK(feed_all(&d, two + a, b) == FRAME_OK && d.type == 2 && d.len == 3);

    CHECK(frame_encode(1, p, 4, buf, 8) == 0);                 /* 4: too small */
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
