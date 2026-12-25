#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Builds app.c with the variant's startup.c on the real QEMU linker script and runs it.
set -uo pipefail
cd "$(dirname "$0")"
v=${1:-exercise}
command -v arm-none-eabi-gcc >/dev/null || { echo "needs the ARM toolchain: run inside the Docker image (see README)"; exit 2; }
out=$(mktemp -d)
arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -std=c11 -g -Os -Wall -Wextra -I../../components/control-fw/include \
    -nostartfiles -specs=nano.specs -specs=nosys.specs -T../../platform/qemu-mps2/linker.ld -Wl,--gc-sections \
    "$v/startup.c" app.c ../../platform/qemu-mps2/hal_qemu.c ../../platform/common/hal_print.c -o "$out/boot.elf" || exit 1
timeout 20 qemu-system-arm -M mps2-an385 -cpu cortex-m3 -nographic -semihosting-config enable=on,target=native \
    -kernel "$out/boot.elf" | tee "$out/log"
rc=${PIPESTATUS[0]}
rm -rf "$out"
[ $rc -eq 0 ] && echo "MODULE 03 ($v): PASS" || echo "MODULE 03 ($v): FAIL (rc=$rc)"
exit $rc
