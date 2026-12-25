/* SPDX-License-Identifier: Apache-2.0 */
/* Memory layout for QEMU virt, RV32IMAC. The board has no flash we need: QEMU
 * loads the ELF into RAM at 0x80000000 and starts there, so .data is already in
 * place and startup only clears .bss.
 * The simulated accelerator registers get a fixed address, like on the Cortex-M3. */
OUTPUT_ARCH(riscv)
ENTRY(_start)

MEMORY
{
    RAM  (rwx) : ORIGIN = 0x80000000, LENGTH = 1M
    MMIO (rw)  : ORIGIN = 0x81F00000, LENGTH = 4K
}

/* code is read-only and executable, data is writable and not executable */
PHDRS
{
    text PT_LOAD FLAGS(5);
    data PT_LOAD FLAGS(6);
}

_stack_size = 16K;

SECTIONS
{
    .text : {
        KEEP(*(.init))
        *(.text*)
        *(.rodata* .srodata*)
        . = ALIGN(4);
    } > RAM :text

    .data : ALIGN(4) {
        *(.data*)
        /* gp points into the middle of the small data, so one instruction reaches +-2 KB */
        __global_pointer$ = . + 0x800;
        *(.sdata*)
        . = ALIGN(4);
    } > RAM :data

    .bss (NOLOAD) : ALIGN(4) {
        _sbss = .;
        *(.sbss* .bss*)
        *(COMMON)
        . = ALIGN(4);
        _ebss = .;
    } > RAM :data

    . = ALIGN(16);
    _heap_start = .;

    .accel_regs (NOLOAD) : { KEEP(*(.accel_regs)) } > MMIO

    _estack = ORIGIN(RAM) + LENGTH(RAM);
    _heap_end = _estack - _stack_size;
}

ASSERT(_start == ORIGIN(RAM), "QEMU jumps to the first byte of RAM, so _start has to be there")
