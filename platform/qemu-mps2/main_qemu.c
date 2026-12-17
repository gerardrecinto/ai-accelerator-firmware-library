#include "hwtests.h"
#include "accel_hal.h"

int main(void)
{
    hal_puts("accelerator-firmware-lab: QEMU mps2-an385 (Cortex-M3), simulated device\n");
    int fails = hwtests_run();
    return fails ? 1 : 0;
}
