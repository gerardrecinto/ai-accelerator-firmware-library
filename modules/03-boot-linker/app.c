// SPDX-License-Identifier: Apache-2.0
// Module 03: what must be true before main() runs.
#include <stdint.h>
#include "accel_hal.h"

int g_magic = 0xC0FFEE;   /* .data: initial value lives in flash, startup copies it to RAM */
int g_zero;               /* .bss: startup must zero it */
const char g_text[] = "rodata stays in flash";


int main(void)
{
    hal_puts("g_magic = ");
    hal_put_hex((uint32_t)g_magic);
    hal_puts(g_magic == 0xC0FFEE ? "  data ok\n" : "  data BROKEN (startup did not copy .data)\n");
    hal_puts(g_zero == 0 ? "bss ok\n" : "bss BROKEN\n");
    hal_puts(g_text);
    hal_puts("\n");
    return g_magic == 0xC0FFEE && g_zero == 0 ? 0 : 1;
}
