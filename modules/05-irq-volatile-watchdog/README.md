# Module 05: Interrupts vs polling, volatile flags, watchdog timers, fault recovery

```mermaid
flowchart TD
  main[main loop]:::a -->|kick every pass| wdt[watchdog counter]:::d
  isr[interrupt handler]:::c -->|fired = 1| flag((flag)):::b
  main -->|reads| flag
  wdt -->|reaches 0| rst[reset + fault code]:::a
  main -->|stuck| wdt
  poll[polling STATUS.DONE]:::c -.->|alternative| isr
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Two ways to learn that hardware finished: poll a status register, or take an interrupt. A flag shared between a handler and the main loop must be `volatile` (and `sig_atomic_t` or an atomic), or the optimizer keeps it in a register and the loop never sees the change. This bug only appears with optimization on, so debug builds hide it. A watchdog resets the system if software stops kicking it, which turns a silent hang into a recorded fault and a recovery path.

**Memory aid:** **FLAG-W**: **F**lag shared with an interrupt must be volatile, **L**eave the handler short, **A**tomic size matters, **G**uard with a timeout, **W**atchdog needs a kick.

## Run it
`modules/check.sh 05 solution`, and in the real code: `ctrlfw_poll`, `ctrlfw_isr` and the watchdog in `model.c`

Expected output:

```
all checks passed
MODULE 05 (solution): PASS```
```

## Your turn (deliberately broken)
wait_for_irq spins forever at -O2. Fix the one-word cause. Then implement the watchdog counter. After that read ctrlfw.c and trace what happens when `stall` stops the kick.

```
modules/check.sh 05             # grades your fix
modules/check.sh 05 solution    # the reference, try not to peek
```

## Interview questions
**Q: Why does the loop hang at -O2 but not -O0?**
The compiler proves nothing in the loop writes the flag, loads it once and spins on the register. volatile forces a load each pass.

**Q: Is volatile enough for sharing between threads?**
No. It gives no atomicity or ordering between threads. Use C11 atomics. For a handler on one core with a word-sized flag, volatile sig_atomic_t is the classic answer.

**Q: Polling or interrupts?**
Poll when completion is fast and latency is bounded, interrupt when the CPU has other work. This lab supports both and tests both.

**Q: What should recovery after a watchdog reset do?**
Record why (reset cause), reinitialise to a known state, report to the host, never resume mid-command.

## Why this matters in firmware CI/CD
Hangs are the most expensive failure on a device farm. A watchdog plus a timeout in the driver turns "job stuck for 6 hours" into a failed test with a fault code in the log.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
