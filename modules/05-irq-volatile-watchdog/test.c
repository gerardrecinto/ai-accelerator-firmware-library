// SPDX-License-Identifier: Apache-2.0
#include <stdio.h>
#include "api.h"
static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
int main(void)
{
    wdt_t w;
    wdt_arm(&w, 3);
    CHECK(wdt_tick(&w) == 0 && wdt_tick(&w) == 0);
    wdt_kick(&w);
    CHECK(wdt_tick(&w) == 0 && wdt_tick(&w) == 0);
    CHECK(wdt_tick(&w) == 1);            /* expires after 3 ticks without a kick */
    CHECK(wdt_tick(&w) == 0);            /* fires once, not on every later tick */
    wdt_t off = { 3, 3, 0 };
    CHECK(wdt_tick(&off) == 0 && wdt_tick(&off) == 0 && wdt_tick(&off) == 0);   /* disarmed: never fires */
    irq_install();
    CHECK(wait_for_irq() == 1);          /* hangs forever if the compiler cached the flag in a register */
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
