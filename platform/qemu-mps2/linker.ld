/* SPDX-License-Identifier: Apache-2.0 */
/* Memory layout for QEMU mps2-an385 (Cortex-M3).
 * FLASH: code at 0x00000000, RAM: 0x20000000, PSRAM: 0x21000000.
 * The simulated accelerator register block is placed at a fixed address in
 * PSRAM so firmware reaches it the way real code reaches MMIO. */
ENTRY(Reset_Handler)

MEMORY
{
    FLASH (rx)  : ORIGIN = 0x00000000, LENGTH = 1M
    RAM   (rwx) : ORIGIN = 0x20000000, LENGTH = 1M
    MMIO  (rw)  : ORIGIN = 0x21F00000, LENGTH = 4K
}

_stack_size = 16K;

SECTIONS
{
    .isr_vector : { KEEP(*(.isr_vector)) } > FLASH
    .text : {
        _stext = .;
        *(.text*)
        *(.rodata*)
        . = ALIGN(4);
        _etext = .;
    } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH

    _sidata = LOADADDR(.data);
    .data : {
        _sdata = .;
        *(.data*)
        . = ALIGN(4);
        _edata = .;
    } > RAM AT > FLASH

    .bss (NOLOAD) : {
        _sbss = .;
        *(.bss*)
        *(COMMON)
        . = ALIGN(4);
        _ebss = .;
    } > RAM

    . = ALIGN(8);
    end = .;
    _end = .;

    .accel_regs (NOLOAD) : { KEEP(*(.accel_regs)) } > MMIO

    _estack = ORIGIN(RAM) + LENGTH(RAM);
    _heap_limit = _estack - _stack_size;
}
