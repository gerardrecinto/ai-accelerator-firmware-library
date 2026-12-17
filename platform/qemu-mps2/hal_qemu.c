// SPDX-License-Identifier: Apache-2.0
#include "accel_hal.h"
#include <stddef.h>

#define UART0_BASE 0x40004000u
#define UART_DATA (*(volatile uint32_t *)(UART0_BASE + 0x00))
#define UART_STATE (*(volatile uint32_t *)(UART0_BASE + 0x04))
#define UART_CTRL (*(volatile uint32_t *)(UART0_BASE + 0x08))
#define UART_BAUDDIV (*(volatile uint32_t *)(UART0_BASE + 0x10))
#define UART_TX_FULL 1u

#define NVIC_ISER0 (*(volatile uint32_t *)0xE000E100u)
#define NVIC_ISPR0 (*(volatile uint32_t *)0xE000E200u)

static hal_irq_handler_t g_handler;
static void *g_ctx;

void qemu_uart_init(void)
{
    UART_BAUDDIV = 16;
    UART_CTRL = 1; /* TX enable */
}

void hal_uart_putc(char c)
{
    while (UART_STATE & UART_TX_FULL) {}
    UART_DATA = (uint8_t)c;
}

void hal_puts(const char *s)
{
    while (*s)
        hal_uart_putc(*s++);
}

void hal_put_u32(uint32_t v)
{
    char tmp[10];
    int n = 0;
    do {
        tmp[n++] = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    while (n)
        hal_uart_putc(tmp[--n]);
}

void hal_put_hex(uint32_t v)
{
    hal_puts("0x");
    for (int i = 28; i >= 0; i -= 4)
        hal_uart_putc("0123456789abcdef"[(v >> i) & 0xF]);
}

void hal_irq_set_handler(hal_irq_handler_t fn, void *ctx)
{
    g_handler = fn;
    g_ctx = ctx;
    NVIC_ISER0 = 1u; /* enable IRQ0 */
}

void hal_irq_pend(void)
{
    NVIC_ISPR0 = 1u; /* handler runs as soon as interrupts allow */
}

void accel_irq0_handler(void)
{
    if (g_handler)
        g_handler(g_ctx);
}

uint32_t hal_irq_save(void)
{
    uint32_t primask;
    __asm volatile("mrs %0, primask\n cpsid i" : "=r"(primask)::"memory");
    return primask;
}

void hal_irq_restore(uint32_t state)
{
    __asm volatile("msr primask, %0" ::"r"(state) : "memory");
}

/* semihosting SYS_EXIT_EXTENDED: QEMU turns this into the process exit code */
void hal_exit(int code)
{
    static volatile uint32_t args[2];
    args[0] = 0x20026u; /* ADP_Stopped_ApplicationExit */
    args[1] = (uint32_t)code;
    register uint32_t r0 __asm("r0") = 0x20;
    register volatile uint32_t *r1 __asm("r1") = args;
    __asm volatile("bkpt 0xAB" : "+r"(r0) : "r"(r1) : "memory");
    for (;;) {}
}
