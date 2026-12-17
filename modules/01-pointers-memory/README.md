# Module 01: Pointers, structs, unions, enums, function pointers, stack vs heap, static/const/volatile

```mermaid
flowchart LR
  subgraph STACK[Stack: auto, dies at return]
    s1[int x = 42]:::a
  end
  subgraph HEAP[Heap: malloc until free]
    h1[int *counter]:::b
  end
  subgraph STATIC[".data / .bss: whole program"]
    g1[static int calls]:::c
  end
  p[pointer p]:::d --> s1
  p2[pointer owner]:::d --> h1
  fp[function pointer table]:::d --> fn[on_run]:::c
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
A pointer is an address with a type. The stack holds locals and vanishes when the function returns. The heap lives until you free it. A `static` variable lives for the whole run. A struct is laid out in memory with padding; on a wire you pack it. A union lets two types share bytes (the safe way to read a float's bits). A function pointer is an address of code, which is how a dispatch table works. `const` stops writes through a name. `volatile` tells the compiler that every access really happens.

**Memory aid:** **SHEEP**: **S**tack dies at return, **H**eap lives until free, **E**num names a number, **E**very pointer needs an owner, **P**ack structs on the wire.

## Run it
`gcc -o demo modules/01-pointers-memory/demo.c && ./demo`

Expected output:

```
*p=42 *heap=7 sizeof(packet_t)=12
offsets: op=0 addr=4 len=8
1.0f as bits: 0x3f800000
table[CMD_RUN](41)=42
counter()=3
reg=11```
```

## Your turn (deliberately broken)
make_counter returns a pointer to a dead stack variable. lookup_op needs a function pointer table. float_to_bits needs a union. The wire header is padded to 12 bytes and must be 7.

```
modules/check.sh 01             # grades your fix
modules/check.sh 01 solution    # the reference, try not to peek
```

## Interview questions
**Q: What is wrong with returning &local?**
The stack frame is gone, so the pointer dangles. Return heap storage, a static, or let the caller pass the buffer in.

**Q: Why is `*(uint32_t *)&f` a bug?**
It breaks strict aliasing, so the optimizer may reorder or drop it. Use a union or memcpy.

**Q: When do you use volatile?**
For memory the compiler cannot see change: MMIO registers and flags written by an interrupt. It does not make anything atomic.

**Q: Why pack a struct?**
A wire or register format has an exact layout. Padding changes it. The cost is slower or unaligned access on some cores.

## Why this matters in firmware CI/CD
Firmware has no OS to catch a dangling pointer. It shows up as a corrupt command queue three hours into a soak test. CI runs ASan on the host build so these die in the pull request, not on the board.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
