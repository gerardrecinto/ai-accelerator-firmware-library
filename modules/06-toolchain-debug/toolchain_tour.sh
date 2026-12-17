#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Walk one small C file from source to executable and look at every artifact on the way.
#   modules/06-toolchain-debug/toolchain_tour.sh
set -euo pipefail
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"
cat > add.h <<'H'
#define SCALE 3
int scale_add(int a, int b);
H
cat > add.c <<'C'
#include "add.h"
int g_calls = 5;          /* .data */
int g_zero;               /* .bss */
int scale_add(int a, int b) { g_calls++; return (a + b) * SCALE; }
C
cat > main.c <<'C'
#include <stdio.h>
#include "add.h"
int main(void) { printf("%d\n", scale_add(1, 2)); return 0; }
C
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
step "1 preprocess: gcc -E   (includes pasted in, SCALE replaced)";  gcc -E add.c | grep -v '^#' | grep -v '^$'
step "2 compile: gcc -S -O0   (C to assembly)";                      gcc -S -O0 add.c -o add.s; grep -vE '^\s*\.' add.s | head -14
step "2b same function at -O2";                                       gcc -S -O2 add.c -o add_O2.s; grep -cE '^\s+[a-z]+' add.s | sed 's/^/-O0 instruction lines: /'; grep -cE '^\s+[a-z]+' add_O2.s | sed 's/^/-O2 instruction lines: /'
step "3 assemble: gcc -c   (object file, machine code, symbols not yet placed)"; gcc -c add.c -o add.o; file add.o | sed 's/,.*//'
step "   nm add.o   (U = needed from elsewhere, T = code, D = data, B = bss)"; nm add.o
step "   size add.o"; size add.o
step "4 link: gcc add.o main.o"; gcc -c main.c -o main.o; nm main.o | grep -E 'scale_add|printf'; gcc add.o main.o -o app; ./app
step "   readelf -S   (sections the linker laid out)"; readelf -S app | grep -E '\.text|\.data|\.bss|\.rodata' | awk '{print $2, $3}' || true
step "   objdump -d scale_add (the machine code)"; objdump -d app --disassemble=scale_add 2>/dev/null | tail -12
step "5 static library vs shared library"
ar rcs libadd.a add.o; gcc -fPIC -shared add.c -o libadd.so
gcc main.c -L. -ladd -static-libgcc -o app_static_lib 2>/dev/null || gcc main.c libadd.a -o app_static_lib
gcc main.c -L. -ladd -o app_shared -Wl,-rpath,'$ORIGIN'
printf 'static lib: %s bytes (code copied into the executable)\n' "$(stat -c %s app_static_lib 2>/dev/null || stat -f %z app_static_lib)"
printf 'shared lib:\n'; ldd app_shared 2>/dev/null | grep libadd || otool -L app_shared | grep libadd
step "6 optimization levels change size"
for o in -O0 -O1 -O2 -Os; do gcc $o -c add.c -o t.o; printf '%s text bytes: %s\n' "$o" "$(size t.o | awk 'NR==2{print $1}')"; done
step "7 cross-compile for ARM Cortex-M3 (only if the ARM toolchain is installed)"
if command -v arm-none-eabi-gcc >/dev/null; then
  arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -Os -c add.c -o add_arm.o
  file add_arm.o | sed 's/,.*//;s/^[^:]*: //'; arm-none-eabi-objdump -d add_arm.o | sed -n '/scale_add>:/,/^$/p' | head -10
else echo "skipped: arm-none-eabi-gcc not found (run in the Docker image)"; fi
step "8 clang gives the same flow"
if command -v clang >/dev/null; then clang -O2 -c add.c -o add_clang.o && size add_clang.o | tail -1; else echo "skipped: no clang"; fi
