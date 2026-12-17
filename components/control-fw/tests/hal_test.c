// SPDX-License-Identifier: Apache-2.0
/* silent HAL for control-fw unit tests (no driver needed) */
#include "accel_hal.h"
void hal_puts(const char *s) { (void)s; }
void hal_put_u32(uint32_t v) { (void)v; }
void hal_put_hex(uint32_t v) { (void)v; }
void hal_irq_set_handler(hal_irq_handler_t fn, void *ctx) { (void)fn; (void)ctx; }
void hal_irq_pend(void) {}
uint32_t hal_irq_save(void) { return 0; }
void hal_irq_restore(uint32_t s) { (void)s; }
void hal_exit(int code) { (void)code; }
