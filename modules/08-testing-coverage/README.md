# Module 08: Unit tests, gcov, llvm-cov, sanitizers, static analysis, coverage from bare metal

```mermaid
flowchart LR
  subgraph HOST[Host builds]
   t1[cmocka C tests]:::a
   t2[GoogleTest C++]:::a
   cov1[gcov + gcovr]:::b
   cov2[llvm-profdata + llvm-cov]:::b
   san[ASan UBSan TSan]:::c
   st[clang-tidy cppcheck]:::d
  end
  subgraph TARGET[QEMU firmware, no filesystem]
   inst[-finstrument-functions]:::a --> tbl[hit table in RAM]:::b --> frame[CRC frames on UART]:::c
  end
  frame --> rep[cov_report.py: nm maps addresses to functions]:::d
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Host builds get every tool: unit tests, two coverage toolchains, three sanitizers and two static analyzers. Bare-metal code has no filesystem, so gcov cannot write its files. This library instruments function entry, counts hits in a small RAM table, and at the end sends the table over the UART as CRC-checked frames. A host script decodes the frames and uses `nm` to turn addresses back into function names. Limits: this is function coverage, not line or branch. Measured cost on this firmware: code 6668 to 9016 bytes (+2348), RAM 40 to 2092 bytes (+2052). Timing changes on every call, and QEMU is not cycle accurate, so this repo reports no timing number.

**Memory aid:** **TCSS**: **T**est it, **C**over it, **S**anitize it, **S**can it.

## Run it
Host: `tools/lanes.sh gcov` and `tools/lanes.sh llvm` (reports land in artifacts/coverage/). Target: `make fw COV=1 BUILD=build/qemu-cov && python3 tools/qemu_run.py build/qemu-cov/hwtest.elf --capture cov.log && python3 tools/cov_report.py cov.log build/qemu-cov/hwtest.elf`

Expected output:

```
Function coverage from serial export (firmware without a filesystem)
--------------------------------------------------------------------
file                                covered    total
comm-fw/src/dma.c                         7        7
comm-fw/src/frame.c                       1        2
comm-fw/src/queues.c                      5        5
comm-fw/src/ringbuf.c                     5        5
control-fw/src/ctrlfw.c                   7        7
control-fw/src/model.c                   11       11
driver-if/src/driver.c                   18       18
--------------------------------------------------------------------
TOTAL 54/55 functions = 98.2%
never entered: frame_encode
hash table: 54 of 256 slots used, 0 lost
   text	   data	    bss	    dec	    hex	filename
   6668	     80	     40	   6788	   1a84	build/qemu/hwtest.elf
   9016	     80	   2092	  11188	   2bb4	build/qemu-cov/hwtest.elf
```

## Your turn (deliberately broken)
frame.c is at 98.21% lines with the starter tests. Add four tests until it is 100%, then name a branch that is still never taken. Coverage tells you what ran, not that it was checked.

```
modules/check.sh 08             # grades your fix
modules/check.sh 08 solution    # the reference, try not to peek
```

## Interview questions
**Q: Line vs branch vs function coverage?**
Lines executed; each side of each decision; each function entered. Branch is stricter. Function coverage is the cheapest to collect on a device.

**Q: Why can 100% coverage still miss a bug?**
It only shows the code ran. A test with no assertion covers a line and checks nothing.

**Q: ASan vs TSan?**
ASan finds memory errors (overflow, use after free). TSan finds data races. They cannot run in the same binary, so CI has two lanes.

**Q: What does instrumentation cost on a device?**
Code size, RAM for counters, and extra time per call. On a hard real-time path that can change behavior, so you instrument a test build, never the shipping one.

## Why this matters in firmware CI/CD
Coverage numbers go to a build and coverage page (see `dashboard/`). A drop in the number between two daily SDKs is a signal to look at, as long as people know what the number does and does not mean. `frame_encode` shows as never entered above because it first runs while the report is being sent, after the table was snapshotted: the exporter changes the thing it measures.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
