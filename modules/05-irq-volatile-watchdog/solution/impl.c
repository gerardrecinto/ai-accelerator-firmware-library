// SPDX-License-Identifier: Apache-2.0
// SOLUTION 05
// Part A: the "interrupt" here is a POSIX signal, which behaves like one for this bug.
// Part B: a watchdog counter.
#include <signal.h>
#include <string.h>
#include <unistd.h>
#include "../api.h"

static volatile sig_atomic_t fired;     /* the handler writes it, the loop reads it: tell the compiler */

static void irq_handler(int sig)
{
    (void)sig;
    fired = 1;
}

void irq_install(void)
{
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = irq_handler;
    sigaction(SIGALRM, &sa, NULL);
    ualarm(100000, 0);
}

int wait_for_irq(void)
{
    while (!fired) {
        /* spin */
    }
    return 1;
}

void wdt_arm(wdt_t *w, uint32_t reload)
{
    w->reload = w->count = reload;
    w->armed = 1;
}

void wdt_kick(wdt_t *w) { w->count = w->reload; }

int wdt_tick(wdt_t *w)
{
    if (!w->armed || w->count == 0)
        return 0;
    w->count--;
    if (w->count == 0) {
        w->armed = 0;               /* report expiry once */
        return 1;
    }
    return 0;
}
