// SPDX-License-Identifier: Apache-2.0
/* Minimal hardware abstraction layer. Three backends:
 *   components/driver-if/host      Linux/macOS process (tests, sanitizers, coverage)
 *   platform/qemu-mps2      bare-metal Cortex-M3 on QEMU
 *   platform/qemu-virt-rv32 bare-metal RISC-V (RV32IMAC) on QEMU */
#ifndef ACCEL_HAL_H
#define ACCEL_HAL_H
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*hal_irq_handler_t)(void *ctx);

void hal_puts(const char *s);
void hal_put_u32(uint32_t v);
void hal_put_hex(uint32_t v);
/* register the handler that runs when the simulated device raises its IRQ line */
void hal_irq_set_handler(hal_irq_handler_t fn, void *ctx);
/* device side: raise the IRQ line (host: calls handler, target: pends it in the interrupt controller) */
void hal_irq_pend(void);
/* mask/unmask interrupts around a critical section, returns previous state */
uint32_t hal_irq_save(void);
void hal_irq_restore(uint32_t state);
/* end of test run: exit code goes to the host (semihosting on Cortex-M3, test device on RISC-V) */
void hal_exit(int code);

#ifdef __cplusplus
}
#endif
#endif
