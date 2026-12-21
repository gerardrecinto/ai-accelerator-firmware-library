// SPDX-License-Identifier: Apache-2.0
// EXERCISE 12. Run: modules/check.sh 12
// Rules: symmetric INT8 with range [-127, 127]. Round to nearest (half away from zero), then clamp.
// Accumulate dot products in int32. Requantize with a 64-bit product so it cannot overflow.
#include <math.h>
#include "../api.h"

int8_t q_sat8(int32_t v)
{
    return (int8_t)v; /* TODO: clamp to [-127, 127]. A cast wraps 200 to -56. */
}

float q_scale(const float *x, uint32_t n)
{
    (void)x; (void)n;
    return 1.0f; /* TODO: max|x| / 127, and 1.0f when every value is zero */
}

void q_quantize(const float *x, int8_t *q, uint32_t n, float scale)
{
    for (uint32_t i = 0; i < n; i++)
        q[i] = (int8_t)(x[i] / scale); /* TODO: this truncates toward zero. Round half away from zero, then clamp. */
}

void q_dequantize(const int8_t *q, float *x, uint32_t n, float scale)
{
    for (uint32_t i = 0; i < n; i++) x[i] = (float)q[i] * scale;
}

int32_t q_dot(const int8_t *a, const int8_t *b, uint32_t n)
{
    int8_t acc = 0; /* TODO: an int8 accumulator overflows after two products. Use int32. */
    for (uint32_t i = 0; i < n; i++) acc = (int8_t)(acc + a[i] * b[i]);
    return acc;
}

void q_multiplier(double real, int32_t *m, int *shift)
{
    (void)real;
    *m = 0; *shift = 0; /* TODO: frexp gives real = f * 2^e with f in [0.5, 1). Store f in Q31 and shift = -e. */
}

int8_t q_requant(int32_t acc, int32_t m, int shift)
{
    (void)acc; (void)m; (void)shift;
    return 0; /* TODO: p = (int64_t)acc * m, add half, shift by 31 + shift, clamp. Negative values round away from zero too. */
}

float q_sqnr_db(const float *ref, const float *test, uint32_t n)
{
    (void)ref; (void)test; (void)n;
    return 0.0f; /* TODO: 10*log10(signal energy / error energy), sums in double */
}
