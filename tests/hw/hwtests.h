// SPDX-License-Identifier: Apache-2.0
#ifndef HWTESTS_H
#define HWTESTS_H
/* Hardware-style tests. Same source runs on the host (simulated device in
 * a process) and on QEMU (bare-metal Cortex-M3). Returns failure count. */
int hwtests_run(void);
#endif
