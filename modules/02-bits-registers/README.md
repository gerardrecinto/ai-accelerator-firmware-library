# Module 02: Bitwise operations, masks, register fields, memory-mapped I/O

```mermaid
flowchart LR
  r[STATUS 0x2108]:::a -->|">> 8"| s[0x21]:::b -->|"& 0xFF"| e[ERR_CODE 0x21]:::c
  w[new value]:::d -->|"& mask, << shift"| ins[inserted field]:::b
  old[old register]:::a -->|"& ~(mask << shift)"| clr[cleared field]:::c
  clr --> or(("|")):::d
  ins --> or --> res[new register]:::b
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
A register is a 32-bit number whose bit ranges mean things. To read a field, shift down then mask. To write one, clear the field, then OR in the value cut to the mask. Memory-mapped I/O means those registers sit at fixed addresses and you reach them through a `volatile` pointer, so the compiler cannot cache or drop an access. Read-modify-write once: two writes can glitch the device between them.

**Memory aid:** **SCRAM**: **S**hift first, **C**lear the field, **R**ead-modify-write once, **A**nd with the mask, **M**ask the value too.

## Run it
`gcc -Icomponents/control-fw/include modules/02-bits-registers/demo.c -o demo && ./demo`

Expected output:

```
STATUS=0x00000001  ready=1 busy=0 done=0 error=0 in_reset=0 err_code=0x00
STATUS=0x00000002  ready=0 busy=1 done=0 error=0 in_reset=0 err_code=0x00
STATUS=0x00002108  ready=0 busy=0 done=0 error=1 in_reset=0 err_code=0x21
CTRL=0x9```
```

## Your turn (deliberately broken)
Implement the field helpers, popcount and is_pow2. Then find why status_err_code returns the wrong value. It is the same mistake as the register mask bug in the regression patches.

```
modules/check.sh 02             # grades your fix
modules/check.sh 02 solution    # the reference, try not to peek
```

## Interview questions
**Q: How do you set bits 7:4 to 0x5 without touching the rest?**
`reg = (reg & ~(0xF << 4)) | ((0x5 & 0xF) << 4)`. Clear first, then OR.

**Q: Why mask the value as well as the field?**
A value wider than the field would spill into its neighbours.

**Q: What is a write-1-to-clear bit?**
Writing 1 clears it, writing 0 does nothing. It avoids a read-modify-write race with the hardware setting another bit. This lab fakes it with an IRQ_CLR register.

**Q: What does volatile do on an MMIO pointer?**
Forces a real load or store at every access, in order against other volatile accesses. It does not add a memory barrier.

## Why this matters in firmware CI/CD
One wrong mask in a header (patch 01 in `regress/`) changes an error code and every layer above it still compiles. CI catches it with an API hash gate plus a test that sends each error code through the whole stack.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
