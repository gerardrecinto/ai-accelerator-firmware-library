// SPDX-License-Identifier: Apache-2.0
#include <math.h>
#include "../api.h"

int8_t q_sat8(int32_t v) { return (int8_t)(v > 127 ? 127 : v < -127 ? -127 : v); }

float q_scale(const float *x, uint32_t n)
{
    float mx = 0.0f;
    for (uint32_t i = 0; i < n; i++) {
        float a = fabsf(x[i]);
        if (a > mx) mx = a;
    }
    return mx == 0.0f ? 1.0f : mx / 127.0f;
}

void q_quantize(const float *x, int8_t *q, uint32_t n, float scale)
{
    for (uint32_t i = 0; i < n; i++) {
        float v = x[i] / scale;
        int32_t r = (int32_t)(v >= 0.0f ? v + 0.5f : v - 0.5f);
        q[i] = q_sat8(r);
    }
}

void q_dequantize(const int8_t *q, float *x, uint32_t n, float scale)
{
    for (uint32_t i = 0; i < n; i++) x[i] = (float)q[i] * scale;
}

int32_t q_dot(const int8_t *a, const int8_t *b, uint32_t n)
{
    int32_t acc = 0;
    for (uint32_t i = 0; i < n; i++) acc += (int32_t)a[i] * (int32_t)b[i];
    return acc;
}

void q_multiplier(double real, int32_t *m, int *shift)
{
    int e;
    double f = frexp(real, &e);            /* real = f * 2^e, f in [0.5, 1) */
    int64_t q = (int64_t)llround(f * 2147483648.0); /* f in Q31 */
    if (q == (1LL << 31)) { q >>= 1; e++; }
    *m = (int32_t)q;
    *shift = -e;                           /* real = m * 2^-31 * 2^-shift */
}

int8_t q_requant(int32_t acc, int32_t m, int shift)
{
    int64_t p = (int64_t)acc * (int64_t)m;
    int total = 31 + shift;
    int64_t half = 1LL << (total - 1);
    int64_t r = p >= 0 ? (p + half) >> total : -((-p + half) >> total);
    return q_sat8(r > 2147483647LL ? 2147483647 : r < -2147483647LL ? -2147483647 : (int32_t)r);
}

float q_sqnr_db(const float *ref, const float *test, uint32_t n)
{
    double s = 0.0, e = 0.0;
    for (uint32_t i = 0; i < n; i++) {
        double d = (double)ref[i] - (double)test[i];
        s += (double)ref[i] * (double)ref[i];
        e += d * d;
    }
    if (e == 0.0) return 200.0f;
    return (float)(10.0 * log10(s / e));
}
