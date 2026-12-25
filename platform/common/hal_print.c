// SPDX-License-Identifier: Apache-2.0
/* Serial printing shared by every target. A target only supplies hal_uart_putc(). */
#include "accel_hal.h"

void hal_uart_putc(char c);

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
