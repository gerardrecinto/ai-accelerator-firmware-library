// SPDX-License-Identifier: Apache-2.0
// Module 12 demo: INT8 matvec on a layer whose rows differ 40x in size.
// Per-tensor uses one scale for the whole matrix. Per-row (per-channel) uses one per output.
#include <stdio.h>
#include "api.h"

#define R 8
#define C 64
static uint32_t lcg = 12345u;
static float rnd(void) { lcg = lcg * 1664525u + 1013904223u; return ((float)(lcg >> 8) / 8388608.0f) - 1.0f; }

int main(void)
{
    static float w[R][C], x[C], ref[R], out_t[R], out_c[R], dq[R][C];
    float wsq_t, wsq_c, r0_t, r0_c;
    static int8_t qw[R][C], qx[C];
    for (int r = 0; r < R; r++) {
        float mag = 0.05f + 1.95f * (float)r / (R - 1);          /* row 0 is 0.05, row 7 is 2.0 */
        for (int c = 0; c < C; c++) w[r][c] = rnd() * mag;
    }
    for (int c = 0; c < C; c++) x[c] = rnd();
    for (int r = 0; r < R; r++) {
        double s = 0;
        for (int c = 0; c < C; c++) s += (double)w[r][c] * x[c];
        ref[r] = (float)s;
    }
    float sx = q_scale(x, C), so = q_scale(ref, R);              /* output scale from a calibration run */
    q_quantize(x, qx, C, sx);

    float st = q_scale(&w[0][0], R * C);                          /* one scale for all 512 weights */
    for (int r = 0; r < R; r++) {
        q_quantize(w[r], qw[r], C, st);
        int32_t m; int sh;
        q_multiplier((double)st * sx / so, &m, &sh);
        out_t[r] = (float)q_requant(q_dot(qw[r], qx, C), m, sh) * so;
        q_dequantize(qw[r], dq[r], C, st);
    }
    wsq_t = q_sqnr_db(&w[0][0], &dq[0][0], R * C);
    r0_t = q_sqnr_db(w[0], dq[0], C);
    for (int r = 0; r < R; r++) {
        float sr = q_scale(w[r], C);                              /* one scale per row */
        q_quantize(w[r], qw[r], C, sr);
        int32_t m; int sh;
        q_multiplier((double)sr * sx / so, &m, &sh);
        out_c[r] = (float)q_requant(q_dot(qw[r], qx, C), m, sh) * so;
        q_dequantize(qw[r], dq[r], C, sr);
    }
    wsq_c = q_sqnr_db(&w[0][0], &dq[0][0], R * C);
    r0_c = q_sqnr_db(w[0], dq[0], C);
    printf("weights: %d x %d, row magnitude 0.05 to 2.00\n", R, C);
    printf("per-tensor scale %.5f: weight SQNR %.1f dB, output SQNR %.1f dB\n", st, wsq_t, q_sqnr_db(ref, out_t, R));
    printf("per-row scales:        weight SQNR %.1f dB, output SQNR %.1f dB\n", wsq_c, q_sqnr_db(ref, out_c, R));
    printf("row 0 weights only:    per-tensor %.1f dB, per-row %.1f dB\n", r0_t, r0_c);
    printf("output step %.3f is the limit on both output numbers\n", so);
    return 0;
}
