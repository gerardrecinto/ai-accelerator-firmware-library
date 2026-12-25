# Module 03: Boot sequence, vector table, linker script, memory layout

```mermaid
flowchart TD
  pwr[Power on / reset]:::a --> vt[CPU reads vector table: SP, then Reset_Handler]:::d
  vt --> cp[copy .data flash to RAM]:::b
  cp --> bz[zero .bss]:::b
  bz --> hw[init UART, clocks]:::c
  hw --> m[main]:::a
  subgraph MEM[Memory map]
   F[FLASH 0x00000000: vectors, .text, .rodata, .data image]:::c
   R[RAM 0x20000000: .data, .bss, heap, stack]:::b
   X[MMIO 0x21F00000: accelerator registers]:::d
  end
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Before `main()` runs, something has to build the C world. The CPU loads the stack pointer and jumps to the reset handler. That handler copies initialised globals from flash to RAM (`.data`), zeroes `.bss`, sets up the hardware and calls main. The linker script decides where each section lives: `platform/qemu-mps2/linker.ld`. Skip the `.data` copy and every initialised global reads as 0. RISC-V has no vector table, so its startup sets the stack pointer itself: compare `platform/qemu-virt-rv32/startup.c`.

**Memory aid:** **RDB**: **R**eset vector, **D**ata copy, **B**ss zero. Then main.

## Run it
`make fw && make qemu-run` (inside Docker), or `modules/check.sh 03 solution`

Expected output:

```
g_magic = 0x00c0ffee  data ok
bss ok
rodata stays in flash
MODULE 03 (solution): PASS```
```

## Your turn (deliberately broken)
startup.c in exercise/ is missing the .data copy loop. Run the check, read what g_magic says, then fix it. Open `build/qemu/hwtest.map` afterwards and find where `Reset_Handler` and `g_magic` ended up.

```
modules/check.sh 03             # grades your fix
modules/check.sh 03 solution    # the reference, try not to peek
```

## Interview questions
**Q: What does the linker script do?**
Assigns input sections to memory regions and addresses, and defines symbols like _sdata and _estack that startup code uses.

**Q: Why is .data stored in flash and also in RAM?**
RAM loses its contents at power off, so the initial values live in flash (the load address) and get copied to RAM (the run address).

**Q: Why zero .bss?**
C promises zero for uninitialised globals. RAM comes up with random contents on real hardware. QEMU starts zeroed, so this bug hides here and bites on a board.

**Q: What is in a vector table?**
The initial stack pointer, then handler addresses for reset, faults and interrupts. The core reads it at reset, so its address is fixed.

## Why this matters in firmware CI/CD
A boot bug looks like "works on the emulator, dead on the board". Putting startup code and the linker script under CI with a QEMU run catches the part of that class an emulator can catch, and the Makefile tracks header dependencies so a layout change always rebuilds.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
