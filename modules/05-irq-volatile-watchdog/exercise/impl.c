// SPDX-License-Identifier: Apache-2.0
// EXERCISE 05. Run: modules/check.sh 05   (built with -O2 on purpose)
// Part A: the "interrupt" here is a POSIX signal, which behaves like one for this bug.
// Part B: a watchdog counter.
#include <signal.h>
#include <string.h>
#include <unistd.h>
#include "../api.h"

static int fired;                       /* BUG HUNT: written by the handler, read by the main loop */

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

void wdt_arm(wdt_t *w, uint32_t reload) { (void)w; (void)reload; /* TODO */ }
void wdt_kick(wdt_t *w) { (void)w; /* TODO */ }
int wdt_tick(wdt_t *w) { (void)w; return 0; /* TODO */ }
