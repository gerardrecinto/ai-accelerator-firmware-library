# Module 06: Source to binary: preprocess, compile, assemble, link, libraries, ELF, GDB, sanitizers

```mermaid
flowchart LR
  src[add.c + add.h]:::a -->|"gcc -E"| pre[preprocessed C]:::b
  pre -->|"gcc -S"| asm[assembly .s]:::c
  asm -->|"gcc -c / as"| obj[object .o]:::d
  obj -->|"ld + libs + linker script"| elf[ELF executable]:::a
  elf -->|"objcopy -O binary"| bin[firmware .bin]:::b
  elf -.->|"nm readelf objdump gdb"| tools[inspect]:::c
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Preprocessing pastes headers and expands macros. Compiling turns C into assembly. Assembling turns that into an object file with machine code and a symbol table. Linking resolves symbols across objects and libraries and places sections at addresses. A static library (`.a`) is an archive of objects copied into the executable; a shared library (`.so`) is loaded at run time. The ELF file keeps symbols and debug info; `objcopy` strips it to a raw `.bin` for flashing.

**Memory aid:** **PCAL**: **P**reprocess, **C**ompile, **A**ssemble, **L**ink.

## Run it
`modules/06-toolchain-debug/toolchain_tour.sh` walks one file through every stage and prints each artifact.

Expected output (first part, from a Linux arm64 container; assembly differs on x86 or macOS, the stages are the same):

```

== 1 preprocess: gcc -E   (includes pasted in, SCALE replaced)
int scale_add(int a, int b);
int g_calls = 5;
int g_zero;
int scale_add(int a, int b) { g_calls++; return (a + b) * 3; }

== 2 compile: gcc -S -O0   (C to assembly)
g_calls:
g_zero:
scale_add:
	sub	sp, sp, #16
	str	w0, [sp, 12]
	str	w1, [sp, 8]
	adrp	x0, g_calls
	add	x0, x0, :lo12:g_calls
	ldr	w0, [x0]
	add	w1, w0, 1
	adrp	x0, g_calls
	add	x0, x0, :lo12:g_calls
	str	w1, [x0]
	ldr	w1, [sp, 12]

== 2b same function at -O2
-O0 instruction lines: 18
-O2 instruction lines: 7

== 3 assemble: gcc -c   (object file, machine code, symbols not yet placed)
add.o: ELF 64-bit LSB relocatable

==    nm add.o   (U = needed from elsewhere, T = code, D = data, B = bss)
0000000000000000 D g_calls
0000000000000000 B g_zero
0000000000000000 T scale_add

==    size add.o
   text	   data	    bss	    dec	    hex	filename
    120	      4	      4	    128	     80	add.o

== 4 link: gcc add.o main.o
                 U printf
                 U scale_add
9

==    readelf -S   (sections the linker laid out)
.text PROGBITS
```

## Your turn (deliberately broken)
Three bugs, each with a different sanitizer message: a NULL dereference, a stack buffer overflow, a signed overflow. Read each report before fixing. Then run the failing build under GDB: `gdb -batch -ex run -ex bt ./a.out`.

```
modules/check.sh 06             # grades your fix
modules/check.sh 06 solution    # the reference, try not to peek
```

## Interview questions
**Q: Where do undefined reference errors come from?**
The linker. A declaration compiled fine but no object or library supplies the symbol. Check link order, a missing library, or C++ name mangling.

**Q: -O0 vs -O2 vs -Os?**
No optimization (debuggable), speed, size. Firmware often ships -Os. Always test the flags you ship.

**Q: What does `nm` tell you that `objdump` does not?**
A fast symbol list with type letters: T code, D data, B bss, U undefined. objdump disassembles.

**Q: Segfault, overflow, UB: how do you tell them apart?**
Segfault: a bad address, backtrace in gdb. Overflow: ASan names the object and the line. UB: UBSan prints the exact expression.

## Why this matters in firmware CI/CD
Half of CI is toolchains. Knowing which stage produced an error, and which tool inspects it, is the difference between a five-minute and a five-hour red build.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
