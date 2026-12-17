// SPDX-License-Identifier: Apache-2.0
#include "hwtests.h"
#include "accel_hal.h"
int main(void)
{
    int fails = hwtests_run();
    hal_exit(fails ? 1 : 0);
    return fails ? 1 : 0;
}
