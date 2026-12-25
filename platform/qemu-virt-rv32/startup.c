// SPDX-License-Identifier: Apache-2.0
/* What runs before main() on RISC-V. The Cortex-M3 loads its stack pointer and
 * finds its handlers through a vector table. RISC-V has neither: we set sp and
 * gp by hand and point mtvec at one trap handler. */
#include <stdint.h>
#include "accel_hal.h"

#define CLINT_MSIP0 (*(volatile uint32_t *)0x02000000u)
#define CAUSE_SOFTWARE_IRQ 0x80000003u /* top bit: interrupt, 3: machine software */

extern uint32_t _sbss, _ebss;
extern int main(void);
void accel_irq0_handler(void);
void reset_handler(void);

__attribute__((naked, section(".init"), used)) void _start(void)
{
    __asm volatile(".option push\n"
                   ".option norelax\n" /* the linker may not use gp to load gp */
                   "la gp, __global_pointer$\n"
                   ".option pop\n"
                   "la sp, _estack\n"
                   "j reset_handler");
}

__attribute__((interrupt("machine"), aligned(4))) static void trap_handler(void)
{
    uint32_t cause;
    __asm volatile("csrr %0, mcause" : "=r"(cause));
    if (cause == CAUSE_SOFTWARE_IRQ) {
        CLINT_MSIP0 = 0; /* clear first: the handler may raise it again */
        accel_irq0_handler();
        return;
    }
    hal_puts("UNEXPECTED TRAP mcause=");
    hal_put_hex(cause);
    hal_puts("\n");
    hal_exit(2);
}

__attribute__((used)) void reset_handler(void)
{
    for (uint32_t *p = &_sbss; p < &_ebss; p++)
        *p = 0;
    __asm volatile("csrw mtvec, %0" ::"r"(trap_handler));
    hal_exit(main());
}
