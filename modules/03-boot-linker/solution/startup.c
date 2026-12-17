// SPDX-License-Identifier: Apache-2.0
#include <stdint.h>
#include "accel_hal.h"

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
extern int main(void);
void qemu_uart_init(void);
void accel_irq0_handler(void);
void Reset_Handler(void);
static void Default_Handler(void) { hal_exit(3); }

__attribute__((section(".isr_vector"), used))
const void *const vector_table[] = {
    &_estack, (void *)Reset_Handler, (void *)Default_Handler, (void *)Default_Handler,
    (void *)Default_Handler, (void *)Default_Handler, (void *)Default_Handler,
    0, 0, 0, 0, (void *)Default_Handler, (void *)Default_Handler, 0,
    (void *)Default_Handler, (void *)Default_Handler, (void *)accel_irq0_handler,
};

void Reset_Handler(void)
{
    uint32_t *src = &_sidata, *dst = &_sdata;
    while (dst < &_edata)
        *dst++ = *src++;
    for (dst = &_sbss; dst < &_ebss; dst++)
        *dst = 0;
    qemu_uart_init();
    hal_exit(main());
    for (;;) {}
}
