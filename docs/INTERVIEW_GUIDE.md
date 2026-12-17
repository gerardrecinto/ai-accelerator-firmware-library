# Interview guide: firmware CI/CD and platform engineering

Questions come from the modules (each README has four more). Answer short, then give the cost of your choice.

## Explain the project in 60 seconds
"It is a simulated AI accelerator SDK with four independently versioned components: a ring buffer and framing layer, control firmware with an engine model, a driver interface, and a C++ host layer. Firmware runs on a Cortex-M3 under QEMU and on the host. Around it is a CI platform: pull request validation that only builds what a patch touches, a daily job that pins component SHAs in a manifest, a compatibility gate, immutable publishing and a last known-good pointer. I broke it four ways on purpose and the isolation tool found each one with sanitizers, an API hash gate and git bisect. The hardware is a model I wrote, not a real device, and the README says so."

## Questions, firmware
- Walk me through what happens between power on and main(). (Module 03)
- A global initialised to 5 reads 0 on the board but 5 on the emulator. Why? (.data copy, or a linker address)
- A flag set in an ISR never seems to change in the main loop. (Module 05: volatile, optimizer, -O2)
- Why can a ring buffer use head and tail counters with no full flag? (Module 04)
- You have no filesystem on the target. How do you get coverage off it? (Module 08: counters in RAM, frames over UART, nm on the host)
- What does the watchdog buy you, and what must recovery not do? (Module 05)

## Questions, CI/CD and platform
- Four repos, one SDK. How do you make a reproducible daily build? (Module 09: pin SHAs, manifest, gate)
- A patch to repo A breaks repo B. How do you stop it before merge? (ABI and API hash gate, dependents built in the patch job, `affected.py`)
- How do you keep the last good SDK usable when today's fails? (Write-once publish, atomic pointer, rejected report)
- A bisect says commit X, but X is a typo fix. What happened? (Flaky test, or two bad commits, or stale build dir: this repo's Makefile once had no header dependencies and bisect pointed at the wrong commit)
- Branching and tags for a multi-repo SDK? (docs/BRANCHING.md: component tags, SDK tags, release branches cut at pinned SHAs)
- How do you decide what runs on every patch versus nightly? (Cost and signal: fast lanes per patch, long hardware and coverage lanes daily)

## Questions, debugging
- Segfault, buffer overflow, undefined behavior: three tools. (gdb backtrace, ASan, UBSan)
- A test only fails on the CI box. (Same container locally, same flags, same seed, then diff environments)
- A race that never reproduces. (TSan makes it deterministic: patch 03)

## Trade-offs worth having ready
- Monorepo to start, split when teams or release cadences diverge. Cost of splitting: dependency pinning and cross-repo changes become your problem.
- Pinning exact SHAs gives reproducibility; ranges give flexibility. This repo uses ranges per component and exact SHAs in the manifest.
- Function coverage on target is cheap and coarse; line coverage needs the host build or a bigger runtime.
- QEMU gives a fast, hermetic hardware lane that finds boot, ABI and logic bugs. It does not find timing, bus or silicon bugs. Say that before you are asked.
