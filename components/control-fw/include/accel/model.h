// SPDX-License-Identifier: Apache-2.0
/* Software model of the simulated accelerator engine ("the hardware").
 * Everything in model.c stands in for silicon. It advances one step per
 * accel_model_tick(). */
#ifndef ACCEL_MODEL_H
#define ACCEL_MODEL_H
#include <stdint.h>
#include "accel/regs.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct accel_model {
    accel_regs_t *regs; /* host: heap or static, target: fixed RAM address */
    uint8_t dev_mem[ACCEL_DEVMEM_SIZE];
    uint32_t busy_ticks;
    uint32_t reset_ticks;
    uint32_t wdt_count;
    uint32_t wdt_prev_load;
    uint32_t tick_count;
    int hung;
    void (*irq_cb)(void *ctx);
    void *irq_ctx;
} accel_model_t;

void accel_model_init(accel_model_t *m, accel_regs_t *regs,
                      void (*irq_cb)(void *), void *irq_ctx);
void accel_model_tick(accel_model_t *m);

/* golden reference used by tests to check device results */
void accel_ref_relu(const int8_t *in, uint32_t n, int8_t *out);
int32_t accel_ref_dot(const int8_t *a, const int8_t *b, uint32_t n);
void accel_ref_matvec(const int8_t *w, const int8_t *x, uint32_t rows, uint32_t cols,
                      int32_t *out);

#ifdef __cplusplus
}
#endif
#endif
