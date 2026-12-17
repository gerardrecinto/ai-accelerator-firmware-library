// SPDX-License-Identifier: Apache-2.0
/* Vector table and reset handler. This is what runs before main(). */
#include <stdint.h>
#include "accel_hal.h"

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
extern int main(void);
void qemu_uart_init(void);
void accel_irq0_handler(void);

void Reset_Handler(void);
static void Default_Handler(void);
static void HardFault_Handler(void);

__attribute__((section(".isr_vector"), used))
const void *const vector_table[] = {
    &_estack,                 /* initial stack pointer */
    (void *)Reset_Handler,    /* reset */
    (void *)Default_Handler,  /* NMI */
    (void *)HardFault_Handler,
    (void *)Default_Handler,  /* MemManage */
    (void *)Default_Handler,  /* BusFault */
    (void *)Default_Handler,  /* UsageFault */
    0, 0, 0, 0,
    (void *)Default_Handler,  /* SVC */
    (void *)Default_Handler,  /* DebugMon */
    0,
    (void *)Default_Handler,  /* PendSV */
    (void *)Default_Handler,  /* SysTick */
    (void *)accel_irq0_handler, /* IRQ0: simulated accelerator */
};

void Reset_Handler(void)
{
    uint32_t *src = &_sidata, *dst = &_sdata;
    while (dst < &_edata)
        *dst++ = *src++;            /* copy initialised globals from flash */
    for (dst = &_sbss; dst < &_ebss; dst++)
        *dst = 0;                   /* zero uninitialised globals */
    qemu_uart_init();
    int rc = main();
    hal_exit(rc);
    for (;;) {}
}

static void HardFault_Handler(void)
{
    hal_puts("HARDFAULT\n");
    hal_exit(2);
}

static void Default_Handler(void)
{
    hal_puts("UNEXPECTED EXCEPTION\n");
    hal_exit(3);
}
