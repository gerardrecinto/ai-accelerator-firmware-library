# Module 04: Ring buffers, command queues, simulated DMA

```mermaid
flowchart LR
  host[host driver]:::a -->|push cmd| cq[(command ring)]:::b
  cq -->|pop| fw[control firmware]:::c
  fw -->|program regs| hw[engine model]:::d
  hw -->|done| fw
  fw -->|push| cmpl[(completion ring)]:::b
  cmpl -->|pop| host
  host -.->|DMA host to device| dev[(device memory)]:::d
  dev -.->|DMA device to host| host
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
A ring buffer is a fixed array used as a loop. `head` and `tail` only count up. The slot is `counter & (size - 1)`, which is why the size is a power of two: the counters can wrap at 2^32 and still work. Used bytes are `head - tail`, so no extra full flag. A write that wraps needs two copies: the tail end of the buffer, then the start. The simulated DMA moves a chunk per tick and checks the device address range without overflowing `offset + len`.

**Memory aid:** **CLEAN**: **C**ounters free-run, **L**ength is a power of two, **E**nd wraps with a mask, **A**ll or nothing writes, **N**ever store a full flag.

## Run it
`gcc -Icomponents/comm-fw/include modules/04-ring-dma/demo.c components/comm-fw/src/*.c -o demo && ./demo`

Expected output:

```
write 5: 1, used=5 free=3
write 5 again (no room): 0
read 5, then write 5 (wraps): 1, head=10 tail=5 index=2
dma 40 bytes at 16 per tick: 3 ticks, state=2 (DMA_DONE=2)
dma that does not fit: state=3 (DMA_ERR_RANGE=3)```
```

## Your turn (deliberately broken)
Implement xrb_write and xrb_read with wrap, and dma_ticks. The test allocates exactly 16 bytes so AddressSanitizer catches a write one byte too far. That is patch 02 in the regression set.

```
modules/check.sh 04             # grades your fix
modules/check.sh 04 solution    # the reference, try not to peek
```

## Interview questions
**Q: Why a power-of-two size?**
Wrap is a bit mask, not a modulo, and free-running counters stay correct across 2^32 overflow.

**Q: How do you tell full from empty?**
`head - tail`: 0 is empty, `size` is full. No flag, no wasted slot.

**Q: Single producer, single consumer: what do you need?**
The producer writes data then publishes head with release order; the consumer reads head with acquire. No lock.

**Q: What is the bug in `if (off + len > size)`?**
`off + len` can overflow and wrap past the check. Write `len > size - off` after checking `off <= size`.

## Why this matters in firmware CI/CD
Queues are where a firmware and a driver meet. A one-byte overrun in one is invisible in a unit test and corrupts a neighbour on the board. ASan on the host build is what finds it before a release.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
