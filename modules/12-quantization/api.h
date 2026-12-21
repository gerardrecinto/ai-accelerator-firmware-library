// SPDX-License-Identifier: Apache-2.0
#ifndef M12_API_H
#define M12_API_H
#include <stdint.h>
/* Symmetric INT8: real = scale * q, q in [-127, 127] (never -128, so negation cannot overflow). */
int8_t q_sat8(int32_t v);                                               /* clamp to [-127, 127] */
float q_scale(const float *x, uint32_t n);                              /* max|x| / 127, or 1.0f for all zeros */
void q_quantize(const float *x, int8_t *q, uint32_t n, float scale);    /* round half away from zero, then clamp */
void q_dequantize(const int8_t *q, float *x, uint32_t n, float scale);
int32_t q_dot(const int8_t *a, const int8_t *b, uint32_t n);            /* int32 accumulate, no int8 overflow */
/* real multiplier in (0, 1) as m * 2^-(31 + shift), m in [2^30, 2^31): what an integer-only core stores */
void q_multiplier(double real, int32_t *m, int *shift);
int8_t q_requant(int32_t acc, int32_t m, int shift);                    /* round(acc * m * 2^-(31+shift)), clamp, 64-bit math */
float q_sqnr_db(const float *ref, const float *test, uint32_t n);       /* 10*log10(sum ref^2 / sum (ref-test)^2) */
#endif
