# Regression isolation report

Baseline: `02e71178db11f503ad4702e820b1d07d21443fe0`

Toolchain: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0; Ubuntu clang version 18.1.3 (1ubuntu1); arm-none-eabi-gcc (15:13.2.rel1-2) 13.2.1 20231009; QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.20); cmake version 3.28.3

## Single patch validation

| patch | component | bug class | failing lanes | first failing line |
|---|---|---|---|---|
| 01-status-err-mask | control-fw | incorrect register mask | api, unit, asan, tsan, qemu | `api: API CHANGED in control-fw: recorded 30ab4dda1bf1ec39, headers now hash to 86cf02f9bf13d830` |
| 02-ring-wrap-overflow | comm-fw | buffer overflow, memory corruption | unit, asan, tsan, qemu | `asan: AddressSanitizer: heap-buffer-overflow on address 0x511000000140 at pc 0xffffbe5d5124 bp 0xffffda059820 sp 0xffffda059000` |
| 03-board-post-unlocked | host-os-layer | race condition | asan, tsan | `asan: AddressSanitizer: new-delete-type-mismatch on 0x504000002050 in thread T5:` |
| 04-enable-before-reset-release | driver-if | invalid initialization sequence | unit, asan, tsan, qemu | `tsan: ThreadSanitizer: signal-unsafe call inside of a signal (pid=3637)` |

## Combinations

11 combinations run. Lane failures not explained by any single member: none observed


## git bisect on a mixed history

History (oldest first):

- `b85140e2` docs: housekeeping 1
- `63500050` apply 01-status-err-mask
- `2676971e` docs: housekeeping 2
- `40d45c93` apply 02-ring-wrap-overflow
- `f3535e23` docs: housekeeping 3
- `2c8309bf` apply 03-board-post-unlocked
- `035d2245` docs: housekeeping 4
- `ef2e96e1` apply 04-enable-before-reset-release
- `cdc27a8d` docs: housekeeping 5

Culprits found in 13 bisect steps:

- `63500050` apply 01-status-err-mask
- `40d45c93` apply 02-ring-wrap-overflow
- `2c8309bf` apply 03-board-post-unlocked
- `ef2e96e1` apply 04-enable-before-reset-release

## Reproduce

```
docker run --rm -v $PWD:/work accel-lab:dev bash -c \
  'regress/repro.sh 03-board-post-unlocked tsan'
```
