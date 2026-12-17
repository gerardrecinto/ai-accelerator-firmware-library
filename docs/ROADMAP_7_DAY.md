# Seven-day roadmap

About three hours a day. Each day ends with something you can run and explain out loud. Do the broken exercise before you read the solution. If you get stuck for 20 minutes, read the hint in the module README, then the solution.

| day | goal | do | you are done when |
|---|---|---|---|
| 1 | C memory and bits | Module 01, Module 02. Read `regs.h`. | `modules/check.sh 01` and `02` pass. You can explain why `&local` dangles and how to set bits 7:4 without touching the rest. |
| 2 | Boot, rings, DMA | Module 03, Module 04. Run `make fw` and open `build/qemu/hwtest.map`. | You can say where `.data` lives in flash and in RAM, and why the ring size is a power of two. |
| 3 | Interrupts, toolchain | Module 05, Module 06. Run `toolchain_tour.sh`. | You can name what each of `-E`, `-S`, `-c` produces and read an ASan report top to bottom. |
| 4 | Host C++ and tests | Module 07, Module 08. Run `tools/lanes.sh gcov llvm tsan`. | You can explain RAII, move-only owners, and why ASan and TSan are separate lanes. |
| 5 | CI/CD shape | Module 09. Run the split demo in `docs/MONOREPO_TO_MULTIREPO.md`. Read `Jenkinsfile` and `Jenkinsfile.daily`. | You can draw the daily SDK flow from memory and say why nothing moves when a lane fails. |
| 6 | Regressions | Module 10, then `python3 regress/isolate.py`. Read `regress/report.md`. | You found the bisect culprit by hand, and you can explain why patch 03 is flaky outside TSan. |
| 7 | Concurrency and wrap-up | Module 11. Then `docs/INTERVIEW_GUIDE.md`. Explain the project out loud for 5 minutes. | All six aggregator exercises are fixed. You can say what is simulated and what is real, without notes. |

## Daily habit (20 minutes)
Pick one question from `docs/INTERVIEW_GUIDE.md`, answer it out loud, then check the model answer. Short answers. State the trade-off.

## If you only have one day
Module 04, Module 05, `tools/lanes.sh all`, and read `regress/report.md`.
