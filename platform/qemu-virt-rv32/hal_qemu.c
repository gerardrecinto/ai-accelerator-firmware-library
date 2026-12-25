// SPDX-License-Identifier: Apache-2.0
#include "accel_hal.h"

#define UART_THR (*(volatile uint8_t *)0x10000000u)  /* 16550: write a byte to send it */
#define UART_LSR (*(volatile uint8_t *)0x10000005u)
#define UART_TX_EMPTY 0x20u

#define CLINT_MSIP0 (*(volatile uint32_t *)0x02000000u) /* software interrupt, our IRQ line */
#define TEST_FINISHER (*(volatile uint32_t *)0x00100000u) /* ends QEMU with an exit code */

#define MSTATUS_MIE 0x8u
#define MIE_MSIE 0x8u

static hal_irq_handler_t g_handler;
static void *g_ctx;

void hal_uart_putc(char c)
{
    while (!(UART_LSR & UART_TX_EMPTY)) {}
    UART_THR = (uint8_t)c;
}

void hal_irq_set_handler(hal_irq_handler_t fn, void *ctx)
{
    g_handler = fn;
    g_ctx = ctx;
    __asm volatile("csrs mie, %0" ::"r"(MIE_MSIE));
    __asm volatile("csrs mstatus, %0" ::"r"(MSTATUS_MIE) : "memory");
}

void hal_irq_pend(void)
{
    CLINT_MSIP0 = 1; /* handler runs as soon as interrupts allow */
}

void accel_irq0_handler(void)
{
    if (g_handler)
        g_handler(g_ctx);
}

uint32_t hal_irq_save(void)
{
    uint32_t old;
    __asm volatile("csrrc %0, mstatus, %1" : "=r"(old) : "r"(MSTATUS_MIE) : "memory");
    return old & MSTATUS_MIE;
}

void hal_irq_restore(uint32_t state)
{
    __asm volatile("csrs mstatus, %0" ::"r"(state) : "memory");
}

void hal_exit(int code)
{
    TEST_FINISHER = code ? ((uint32_t)code << 16) | 0x3333u : 0x5555u;
    for (;;) {}
}
