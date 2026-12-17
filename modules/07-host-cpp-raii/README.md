# Module 07: Host C++: RAII, smart pointers, move semantics, extern "C"

```mermaid
flowchart LR
  c[C driver: accel_dev_open]:::a -->|extern C| w[Device wrapper]:::b
  w -->|unique_ptr + deleter| h[(accel_dev_t)]:::c
  mgr[DeviceManager]:::d -->|owns| w
  mgr -->|worker thread| q[(request queue)]:::b
  mgr -->|posts| board[CompletionBoard + mutex]:::a
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
RAII ties a resource to an object's lifetime: constructor acquires, destructor releases, so every exit path (including exceptions) cleans up. A raw owning pointer copied by default makes two owners and a double free. Make it move-only: the move steals the pointer and nulls the source. `std::unique_ptr` with a custom deleter does this for a C handle. `extern "C"` stops the C++ compiler mangling a name so C code can link to it.

**Memory aid:** **ROMEO**: **R**AII, **O**ne owner, **M**ove not copy, **E**xtern "C" at the boundary, **O**nly smart pointers own.

## Run it
Read `components/host-os-layer/include/accel/host.hpp`: `Device` is move-only around a C handle. Try it: `build/unit/components/host-os-layer/devmgr --jobs 8` after `tools/lanes.sh unit`.

Expected output:

```
all checks passed
MODULE 07 (solution): PASS
```

## Your turn (deliberately broken)
Buffer double-frees because the default copy shares a pointer. Make it move-only, add noexcept moves, expose a C-callable function, return unique_ptr. The build fails first (link error from name mangling), then AddressSanitizer reports the double free.

```
modules/check.sh 07             # grades your fix
modules/check.sh 07 solution    # the reference, try not to peek
```

## Interview questions
**Q: What is the rule of five?**
If you define a destructor, copy ctor or copy assign you probably need all five: add move ctor and move assign. Better: the rule of zero, let members own.

**Q: Why mark moves noexcept?**
std::vector only moves on reallocation if the move cannot throw, otherwise it copies.

**Q: unique_ptr or shared_ptr?**
unique_ptr by default. shared_ptr only for real shared ownership, like the CompletionBoard that outlives the manager.

**Q: What does extern "C" change?**
Name mangling and linkage: the symbol is the plain C name. It does not make the function C code.

## Why this matters in firmware CI/CD
The host layer is where firmware meets operating-system code. Leaks and races there show up as flaky nightly runs. The sanitizer lanes (ASan, UBSan, TSan) make them deterministic.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
