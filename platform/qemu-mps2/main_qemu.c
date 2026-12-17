// SPDX-License-Identifier: Apache-2.0
#include "hwtests.h"
#include "accel_hal.h"

#ifdef ACCEL_COV
void cov_export(void);
#endif

int main(void)
{
    hal_puts("ai-accelerator-firmware-library: QEMU mps2-an385 (Cortex-M3), simulated device\n");
    int fails = hwtests_run();
#ifdef ACCEL_COV
    cov_export();
#endif
    return fails ? 1 : 0;
}
