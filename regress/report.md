# Regression isolation report

Baseline: `336383ce166009894fb26d3ce0fee46e757b6c08`

Toolchain: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0; Ubuntu clang version 18.1.3 (1ubuntu1); arm-none-eabi-gcc (15:13.2.rel1-2) 13.2.1 20231009; QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.20); cmake version 3.28.3

## Single patch validation

| patch | component | bug class | failing lanes | first failing line |
|---|---|---|---|---|
| 01-status-err-mask | control-fw | incorrect register mask | api, unit, asan, tsan, qemu | `api: API CHANGED in control-fw: recorded 30ab4dda1bf1ec39, headers now hash to 86cf02f9bf13d830` |
| 02-ring-wrap-overflow | comm-fw | buffer overflow, memory corruption | unit, asan, tsan, qemu | `gtest: [  FAILED  ] test_rb_wraps_with_odd_sizes` |
| 03-board-post-unlocked | host-os-layer | race condition | unit, asan, tsan | `[ RUN      ] Device.ErrorsBecomeExceptionsWithStatus` |
| 04-enable-before-reset-release | driver-if | invalid initialization sequence | unit, asan, tsan, qemu | `gtest: [  FAILED  ] Integration.EveryErrorCodeReachesTheCaller (0 ms)` |

## Combinations

11 combinations run. Lane failures not explained by any single member: none


## git bisect on a mixed history

History (oldest first):

- `a03eb404` docs: housekeeping 1
- `0f59192c` apply 01-status-err-mask
- `b71aa1e4` docs: housekeeping 2
- `e442a609` apply 02-ring-wrap-overflow
- `4d6ae69c` docs: housekeeping 3
- `26415d66` apply 03-board-post-unlocked
- `34336ff7` docs: housekeeping 4
- `58a6af7c` apply 04-enable-before-reset-release
- `2e8ffa6f` docs: housekeeping 5

Culprits found in 13 bisect steps:

- `0f59192c` apply 01-status-err-mask
- `e442a609` apply 02-ring-wrap-overflow
- `26415d66` apply 03-board-post-unlocked
- `58a6af7c` apply 04-enable-before-reset-release

## Reproduce

```
docker run --rm -v $PWD:/work accel-lab:dev bash -c \
  'regress/repro.sh 03-board-post-unlocked tsan'
```
