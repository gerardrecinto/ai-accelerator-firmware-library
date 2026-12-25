# ai-accelerator-firmware-library

**[Live site and interactive demo](https://gerardrecinto.github.io/ai-accelerator-firmware-library/)**

[![ci](https://github.com/gerardrecinto/ai-accelerator-firmware-library/actions/workflows/ci.yml/badge.svg)](https://github.com/gerardrecinto/ai-accelerator-firmware-library/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

A simulated AI accelerator SDK you can build, break, debug and ship, to learn how firmware is written, linked, run, instrumented, tested and integrated into a CI/CD platform. Real C firmware for Cortex-M3 and RISC-V, booted on QEMU, a C++ host layer, four independently versioned components, Jenkins and GitHub Actions pipelines, and 12 hands-on modules with a deliberately broken exercise in each.

The hardware is a model written for this repo. It is not any vendor's chip, and nothing here uses vendor code or documents. See [what is real and what is simulated](docs/LIMITATIONS.md).

## Try it (two commands)

```
git clone https://github.com/gerardrecinto/ai-accelerator-firmware-library && cd ai-accelerator-firmware-library
docker build -t aiafl:dev . && docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/work aiafl:dev tools/lanes.sh qemu
```
The first build downloads the toolchain (a few minutes). The second command builds the firmware and boots it on QEMU. You should end with:
```
[PASS] relu via irq completion
[PASS] matvec via irq completion
HWTEST: 25/25 passed
```
Everything runs in the container, the same on Linux and Apple Silicon. Run all lanes: `docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/work aiafl:dev tools/lanes.sh all` (about a minute after the build).

## Known-good SDK pipeline

A new commit becomes the SDK only if it passes every check. If not, the last good one stays and the first bad commit is named.

```
make integrate        # validate HEAD: publish or reject
make integrate-demo   # good change, injected bug, located, reverted, about a minute
```

It builds with GCC and Clang as a dependency graph, boots the firmware on QEMU, and writes a manifest, CycloneDX SBOM and SHA-256 sums. How it works and what it does not do: [docs/SDK_PIPELINE.md](docs/SDK_PIPELINE.md).

## What is in it

| | |
|---|---|
| **Firmware (C)** | ring buffers, command and completion queues, CRC-16 framing, simulated DMA, a register map with MMIO at a fixed address, boot and startup code, a linker script, IRQ and polling completion, a watchdog, fault injection and recovery |
| **Host (C++17)** | RAII `Device`, move-only handles, a worker-thread `DeviceManager`, a thread-safe `CompletionBoard`, `extern "C"` boundary |
| **Hardware on QEMU** | the same 25 tests run on the host and bare-metal on two boards: `mps2-an385` (Cortex-M3, vector table and NVIC) and `virt` (RV32IMAC, trap handler and CLINT). GCC builds both, and so does Clang with LLD: `tools/lanes.sh matrix` |
| **Four components** | `comm-fw`, `control-fw`, `driver-if`, `host-os-layer`: own version, ABI number, API hash and tests. Start as a monorepo, then [split into repos](docs/MONOREPO_TO_MULTIREPO.md) with one script |
| **CI/CD** | [`Jenkinsfile`](Jenkinsfile) (patch validation, affected components only), [`Jenkinsfile.daily`](Jenkinsfile.daily) (pin SHAs, compatibility gate, build, test, immutable publish, last known-good), [`Jenkinsfile.integration`](Jenkinsfile.integration) (per commit, see above), GitHub Actions running the same lanes |
| **Testing** | cmocka, GoogleTest, gcov + gcovr, llvm-profdata + llvm-cov, ASan, UBSan, TSan, clang-tidy, cppcheck |
| **Coverage with no filesystem** | counters in RAM, CRC frames over the UART, report rebuilt on the host ([module 08](modules/08-testing-coverage/README.md)) |
| **Regressions** | 4 patches (register mask, buffer overflow, race, bad init order), isolation tool: per-patch validation, all 11 combinations, `git bisect` over a mixed history, a report with reproduce commands ([sample](regress/report.md)) |
| **build-board** | [build-board](https://github.com/gerardrecinto/build-board) reads this repo's coverage, test, cppcheck and size output and gates it, and vendors this repo as a submodule. It also has a Jenkins step, a Windows entry and [a skill tree mapped to commands](https://github.com/gerardrecinto/build-board/blob/main/docs/SKILL_TREE.md) |
| **Perf lane** | `tools/lanes.sh perf` times relu and matvec through the driver and writes p50, p95 and throughput JSON. A model on the host CPU, so it catches a slower patch and says nothing about real accelerator speed |
| **Windows** | `tools/ci.bat` runs the Python tool tests, aggregator tests and license check on windows-latest |
| **Build page** | small Django app with a SQL schema, REST API and coverage per file ([docs](docs/DASHBOARD.md)) |
| **Python aggregation** | a concurrent collector for JSON from lab workers, plus six buggy exercises and the fixed versions |

```mermaid
flowchart LR
  app[devmgr C++]:::d --> drv[driver-if]:::c --> comm[comm-fw rings + DMA]:::b --> fw[control-fw]:::a --> hw[engine model]:::a
  hw -. IRQ .-> fw
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```
More in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Learn by fixing it

Twelve modules, easy to hard. Each has a colored diagram, a short idea, a memory aid, a runnable demo with real output, a broken exercise, a checker, interview questions with short answers, and a note on why it matters in CI.

| # | module | you fix |
|---|---|---|
| 01 | [Pointers, structs, unions, function pointers, stack vs heap](modules/01-pointers-memory/README.md) | a dangling pointer, a padded wire header |
| 02 | [Bits, masks, registers, MMIO](modules/02-bits-registers/README.md) | field helpers, a wrong shift/mask order |
| 03 | [Boot, vector table, linker script](modules/03-boot-linker/README.md) | startup code that never copies `.data` (on QEMU) |
| 04 | [Ring buffers, command queues, DMA](modules/04-ring-dma/README.md) | wrap-around, power-of-two rule |
| 05 | [Interrupts, volatile, watchdog](modules/05-irq-volatile-watchdog/README.md) | a flag the optimizer caches (hangs at -O2) |
| 06 | [Toolchain: source to ELF, GDB, sanitizers](modules/06-toolchain-debug/README.md) | NULL deref, buffer overflow, signed overflow |
| 07 | [Host C++: RAII, move, `extern "C"`](modules/07-host-cpp-raii/README.md) | a double free and a link error |
| 08 | [Testing, coverage, static analysis](modules/08-testing-coverage/README.md) | tests until `frame.c` hits 100% |
| 09 | [Manifest, compatibility gate, promotion](modules/09-cicd-manifest/README.md) | write the compatibility check |
| 10 | [Regressions and git bisect](modules/10-regression-bisect/README.md) | find the bad commit |
| 11 | [Concurrent Python aggregation](modules/11-python-aggregation/README.md) | six threading bugs |
| 12 | [INT8 quantization kernels](modules/12-quantization/README.md) | truncation instead of rounding, an int8 accumulator, a 32-bit requantize product |

```
modules/check.sh 01             # grades your fix, exercise fails until you fix it
modules/check.sh 01 solution    # reference solution
```
Inside the container: `docker run --rm -it --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/work aiafl:dev bash`. A [seven-day plan](docs/ROADMAP_7_DAY.md) and an [interview guide](docs/INTERVIEW_GUIDE.md) tie it together.

## What was checked, and how

All of this ran in the Docker image (Ubuntu 24.04, arm64) when this was written. Re-run it yourself.

| claim | command | result |
|---|---|---|
| all lanes pass | `tools/lanes.sh all` | exit 0 |
| firmware tests on QEMU Cortex-M3 | `tools/lanes.sh qemu` | 25/25 |
| same tests, two CPUs, two compilers | `tools/lanes.sh matrix` | 25/25 four times |
| unit tests | `tools/lanes.sh unit` | 8 ctest suites: 30 cmocka tests, 9 + 3 GoogleTest tests, 25 hardware tests on the host, a benchmark smoke test |
| sanitizers | `tools/lanes.sh asan`, `tsan` | clean, with ASan + UBSan and with TSan |
| gcc coverage | `tools/lanes.sh gcov` | 93% of 708 lines in component sources |
| llvm coverage | `tools/lanes.sh llvm` | 92.7% lines, 98.9% functions, 80.5% branches |
| tool tests | `pytest tests/tools aggregator/tests` | 55 passed |
| every module | `tools/check_modules.sh` | every solution passes, every exercise fails |
| regression isolation | `python3 regress/isolate.py` | 4 culprits in 13 bisect steps |
| known-good pipeline | `make integrate-demo` | bad commit rejected and located, revert published |
| same commit, same bytes | `make integrate-repro` | identical package and SBOM from two folders |
| repo split | `tools/split_repos.sh` + `ci/build_split.sh` | builds and tests from 5 repos at pinned SHAs |

Not verified: the Jenkinsfiles on a live Jenkins (every command they call is run here), x86_64 and Windows hosts, and anything about timing on real silicon. Details in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Layout

```
components/        comm-fw  control-fw  driver-if  host-os-layer   (each: VERSION, component.json, CMake, tests)
platform/          one folder per QEMU board (Cortex-M3, RV32): startup, linker script, HAL. common/: shared parts
tests/             hardware tests (host + QEMU), integration, tool tests
tools/             integrate (known-good pipeline), lanes, run_lanes, sdk (manifest), promote, release, affected, split, cov_report
regress/           four patches, isolation tool, sample report
aggregator/        concurrent result collector + six exercises
dashboard/         Django build and coverage page
modules/           twelve learning modules
docs/              architecture, limits, roadmap, interview guide, branching, split guide
```

## Contributing

Small patches, plain words. See [CONTRIBUTING.md](CONTRIBUTING.md). Good first ideas: a Klocwork or Parasoft report importer, a custom QEMU device for the engine, x86_64 results.

Apache-2.0. Thanks for reading it.
