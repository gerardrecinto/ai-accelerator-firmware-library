# Architecture

Everything here is a simulation written for this library. It is not a model of any commercial accelerator, and no vendor documents or code were used.

```mermaid
flowchart TB
  subgraph HOST[Host side]
    app[devmgr CLI]:::d --> mgr[host-os-layer: DeviceManager, Device RAII]:::d
    mgr --> drv[driver-if: bring-up, DMA staging, submit, recover]:::c
  end
  subgraph LINK[Shared by both sides]
    comm[comm-fw: ring buffers, queues, frames, DMA model]:::b
  end
  subgraph DEVICE[Device side]
    fw[control-fw: boot, command loop, watchdog, fault recovery]:::a
    hw[engine model: registers, workloads, fault injection]:::a
  end
  drv -->|command ring| comm -->|pop| fw
  fw -->|program regs| hw
  hw -->|IRQ line| fw
  fw -->|completion ring| comm --> drv
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The four components

| component | language | owns | depends on |
|---|---|---|---|
| comm-fw | C | ring buffer, command and completion queues, serial frames with CRC-16, simulated DMA | none |
| control-fw | C | register map, engine model (the stand-in for silicon), control firmware, watchdog | comm-fw |
| driver-if | C | device bring-up sequence, DMA staging, job submission, timeout and recovery, stable C ABI | control-fw, comm-fw |
| host-os-layer | C++17 | RAII `Device`, worker thread `DeviceManager`, thread-safe `CompletionBoard`, `devmgr` CLI | driver-if |

Each has `VERSION` and `component.json` (ABI number, required ABI and version range, a hash of its public headers). `tools/sdk.py api-check` fails a patch that changes a public header without re-recording that hash. That is the gate that catches a one-line change to a register mask.

## The simulated device (ACCEL-SIM)

- Registers: CTRL, STATUS, command registers, IRQ_STAT and IRQ_CLR, watchdog load and kick, FAULT_INJECT, ID, cycle counter. See `components/control-fw/include/accel/regs.h`.
- Workloads: RELU on int8, DOT (int8 to int32), MATVEC (int8 matrix times vector to int32). Golden reference functions live next to the model so tests can check results.
- Bring-up order the device enforces: assert reset, release reset, wait until it leaves reset, then enable. Enabling early gives `ERR_BAD_INIT`.
- Fault injection: `FI_HANG` (never finishes), `FI_BAD_RESULT` (flips a bit in the output once), `FI_DMA_ERR` (device DMA error once). A watchdog expires if firmware stops kicking it.
- Completion: by IRQ or by polling STATUS, selected at open.

On the host the registers are a heap struct. On QEMU they sit at a fixed address (`0x21F00000` on Cortex-M3, `0x81F00000` on RISC-V) placed by the linker script, so firmware reaches them through a `volatile` pointer the way real code reaches MMIO. In both cases the engine itself is C code that steps once per tick, not hardware. QEMU gives a real Cortex-M3 core running real startup code, a real vector table, a real UART and a real NVIC (the model pends IRQ0 to signal completion). It does not give a custom device.

## Build and CI shape

```mermaid
flowchart LR
  patch[patch / PR]:::a -->|webhook| aff[affected.py: touched + dependents]:::d
  aff --> par[parallel component builds]:::c
  par --> lanes[api, unit, asan, tsan, tidy, cppcheck, qemu, matrix]:::b
  daily[daily cron]:::a --> pin[pin SHAs: sdk-manifest.json]:::d --> gate{compat gate}:::d
  gate --> all[all lanes + coverage + lab]:::b --> pkg[package]:::c --> pub[(immutable artifact repo)]:::b
  pub --> lkg[last-known-good.json]:::a
  gate -.->|reject| rej[rejected/ report]:::a
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

- Host builds: CMake + Ninja (`CMakeLists.txt`, one `CMakeLists.txt` per component). Options: `-DACCEL_SANITIZE=address,undefined|thread`, `-DACCEL_COVERAGE=gcc|llvm`.
- Bare metal: GNU Make (`Makefile`), `-MMD` dependency files, a hand-written linker script and startup code per board. `make fw` builds for Cortex-M3 with GCC. `make fw TARGET=riscv TOOLCHAIN=clang` changes the CPU and the compiler.
- Lanes: `tools/lanes.sh` is the one entry point. Jenkins, GitHub Actions and a person all call it.
- Results: `tools/run_lanes.py` writes `results.json`. `dashboard/` (Django, SQLite) ingests it with the manifest and coverage and serves a build page and a small REST API.

## What is intentionally not here

Real hardware, a vendor ABI, a kernel driver, a performance model. The "ticks" the device reports are simulation steps, not time.
