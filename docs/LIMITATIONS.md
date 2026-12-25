# Limitations

Read this before you quote a number from this repo.

**Simulated hardware**
- The accelerator is a C model with an invented register map. It resembles no real product. Registers behave like registers (volatile, fixed address on target) but write-1-to-clear is faked with a companion IRQ_CLR register because plain memory cannot see writes.
- QEMU `mps2-an385` is a Cortex-M3 board and `virt` is a generic RISC-V one, run here as RV32IMAC. The device sits in firmware, not in QEMU. Its interrupt is raised by software, but it goes through the board's interrupt controller (NVIC, CLINT) and the real handler. A custom QEMU device model would be more faithful and is not done here.
- QEMU TCG is not cycle accurate. Nothing in this repo reports a performance number for the target. "Ticks" are simulation steps.

**Coverage**
- Host builds give line and branch coverage (gcov, llvm-cov). On target you get function-entry coverage only, collected with `-finstrument-functions`. It costs RAM (a 256-slot table, 2 KB) and code (about 2.3 KB here) and changes timing on every call. A function that first runs during the export itself is missed.
- Functions the linker garbage-collects never appear in the target report, so it cannot tell you about code you forgot to link.

**Static analysis**
- clang-tidy and cppcheck run. Klocwork and Parasoft are commercial and are not run here. Both can export SARIF or XML; the dashboard has a place for coverage per file but no importer for those formats yet.

**Platforms**
- Verified: Ubuntu 24.04 container on arm64 (Apple Silicon via Docker Desktop). The image is multi-arch, so Linux x86_64 should work the same; x86_64 has not been run here.
- Host-only builds outside Docker need gcc or clang, CMake, Ninja, cmocka and GoogleTest. The ARM and QEMU lanes need the Docker image.
- Windows is not tested.
- ThreadSanitizer fails with `unexpected memory mapping` on Linux hosts whose kernel uses 32 bits of ASLR entropy (found on the GitHub runner). Fix on the host: `sudo sysctl vm.mmap_rnd_bits=28`. The CI workflow does this. Docker Desktop on a Mac does not hit it.
- Sanitizer lanes use the container's GCC 13. TSan and ASan cannot be combined, so they are separate lanes.

**CI**
- `Jenkinsfile`, `Jenkinsfile.daily` and `ci/Jenkinsfile.component` have not been run on a live Jenkins server. Every step they call (`tools/lanes.sh`, `tools/run_lanes.py`, `tools/sdk.py`, `tools/promote.py`) is run and tested here. GitHub Actions runs the same lanes (see `.github/workflows/ci.yml`).
- The artifact repository is a directory with write protection and a no-overwrite rule. Mapping it to Artifactory or S3 means uploading the same files and turning on that product's overwrite protection. Not done here.

**Bugs in the regression set**
- The four patches are written for this repo. Patch 03 (race) fails the plain unit lane only some of the time and always fails under ThreadSanitizer. That is deliberate and shown in the report.
