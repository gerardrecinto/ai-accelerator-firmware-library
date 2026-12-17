// SPDX-License-Identifier: Apache-2.0
// EXERCISE 08: frame.c is the serial protocol that carries coverage off the device.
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

    /* TODO 1: a frame with an EMPTY payload (len 0). Which decoder state does it skip? */
    /* TODO 2: garbage bytes before the start-of-frame byte must be ignored */
    /* TODO 3: two frames back to back on one decoder */
    /* TODO 4: the buffer given to frame_encode is too small: must return 0 */
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
