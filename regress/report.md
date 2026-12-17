# Regression isolation report

Baseline: `6a77a653b52b8e1444d14eab0d33d243dcd3e948`

Toolchain: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0; Ubuntu clang version 18.1.3 (1ubuntu1); arm-none-eabi-gcc (15:13.2.rel1-2) 13.2.1 20231009; QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.20); cmake version 3.28.3

## Single patch validation

| patch | component | bug class | failing lanes | first failing line |
|---|---|---|---|---|
| 01-status-err-mask | control-fw | incorrect register mask | api, unit, asan, tsan, qemu | `api: API CHANGED in control-fw: recorded 30ab4dda1bf1ec39, headers now hash to 86cf02f9bf13d830` |
| 02-ring-wrap-overflow | comm-fw | buffer overflow, memory corruption | unit, asan, tsan, qemu | `gtest: [  FAILED  ] test_rb_wraps_with_odd_sizes` |
| 03-board-post-unlocked | host-os-layer | race condition | tsan | `tsan: ThreadSanitizer: data race (pid=3639)` |
| 04-enable-before-reset-release | driver-if | invalid initialization sequence | unit, asan, tsan, qemu | `gtest: [  FAILED  ] Integration.EveryErrorCodeReachesTheCaller (0 ms)` |

## Combinations

11 combinations run. Lane failures not explained by any single member: none


## git bisect on a mixed history

History (oldest first):

- `9e555dae` docs: housekeeping 1
- `2a3d03bf` apply 01-status-err-mask
- `58dd319d` docs: housekeeping 2
- `a981acf3` apply 02-ring-wrap-overflow
- `28a19e6d` docs: housekeeping 3
- `de583ad4` apply 03-board-post-unlocked
- `7b7282e8` docs: housekeeping 4
- `6a1ee7b9` apply 04-enable-before-reset-release
- `4addb19f` docs: housekeeping 5

Culprits found in 30 bisect steps:

- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1
- `9e555dae` docs: housekeeping 1

## Reproduce

```
docker run --rm -v $PWD:/work accel-lab:dev bash -c \
  'regress/repro.sh 03-board-post-unlocked tsan'
```
