// SPDX-License-Identifier: Apache-2.0
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "api.h"
static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
int main(void)
{
    CHECK(q_sat8(200) == 127 && q_sat8(-200) == -127 && q_sat8(-128) == -127 && q_sat8(5) == 5);
    float z[3] = { 0, 0, 0 }, x[5] = { 0.5f, -1.27f, 0.0f, 1.0f, -0.004f };
    CHECK(q_scale(z, 3) == 1.0f);
    CHECK(fabsf(q_scale(x, 5) - 0.01f) < 1e-6f);
    int8_t q[5];
    q_quantize(x, q, 5, 0.01f);
    CHECK(q[0] == 50 && q[1] == -127 && q[2] == 0 && q[3] == 100);
    CHECK(q[4] == 0);                              /* -0.4 rounds to 0 */
    float h[4] = { 0.015f, -0.015f, 0.025f, 5.0f };
    q_quantize(h, q, 4, 0.01f);
    CHECK(q[0] == 2 && q[1] == -2 && q[2] == 3);   /* half rounds away from zero, not to even or toward zero */
    CHECK(q[3] == 127);                            /* out of range clamps */
    int8_t a[8], b[8];
    for (int i = 0; i < 8; i++) { a[i] = 100; b[i] = 100; }
    CHECK(q_dot(a, b, 8) == 80000);                /* int8 or int16 accumulators overflow here */
    int8_t c[4] = { -127, 127, -127, 127 };
    CHECK(q_dot(c, c, 4) == 4 * 127 * 127);
    int32_t m; int sh;
    q_multiplier(0.0123, &m, &sh);
    CHECK(m >= (1 << 30) && sh >= 0);
    double back = (double)m / 2147483648.0 / (double)(1ULL << sh);
    CHECK(fabs(back - 0.0123) / 0.0123 < 1e-8);
    q_multiplier(0.5, &m, &sh);
    CHECK(q_requant(1000, m, sh) == 127);          /* 500 clamps */
    q_multiplier(0.01, &m, &sh);
    CHECK(q_requant(1000, m, sh) == 10);
    CHECK(q_requant(-1000, m, sh) == -10);
    CHECK(q_requant(150, m, sh) == 2 && q_requant(-150, m, sh) == -2); /* 1.5 away from zero */
    CHECK(q_requant(2147483647, m, sh) == 127 && q_requant(-2147483647, m, sh) == -127); /* 32-bit product would wrap */
    float r[4] = { 1, -2, 3, -4 }, t[4] = { 1, -2, 3, -4 };
    CHECK(q_sqnr_db(r, t, 4) >= 100.0f);
    t[0] = 1.1f;
    float s = q_sqnr_db(r, t, 4);
    CHECK(s > 34.0f && s < 35.5f);                 /* signal 30, error 0.01: 10*log10(3000) = 34.77 */
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
