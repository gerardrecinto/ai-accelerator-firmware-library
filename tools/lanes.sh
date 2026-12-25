#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# One entry point for every CI lane. Jenkins calls this, so does a human.
#   tools/lanes.sh api|modules|unit|asan|tsan|gcov|llvm|tidy|cppcheck|qemu|matrix|perf|all
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${OUT:-artifacts}
mkdir -p "$OUT"

cfg() { # dir, cmake args...
    local dir=$1; shift
    cmake -S . -B "$dir" -G Ninja -DCMAKE_BUILD_TYPE=Debug "$@" >/dev/null
    cmake --build "$dir"
}

lane_unit()  { cfg build/unit; ctest --test-dir build/unit --output-on-failure; }
lane_asan()  { cfg build/asan -DACCEL_SANITIZE=address,undefined
               ASAN_OPTIONS=detect_leaks=1 ctest --test-dir build/asan --output-on-failure; }
lane_tsan()  { cfg build/tsan -DACCEL_SANITIZE=thread
               TSAN_OPTIONS=halt_on_error=1 ctest --test-dir build/tsan --output-on-failure | tee /tmp/tsan.$$ \
               || { grep -q "unexpected memory mapping" /tmp/tsan.$$ &&
                    echo "hint: this Linux host has high ASLR entropy. Run: sudo sysctl vm.mmap_rnd_bits=28"; return 1; }; }

lane_gcov() {
    cfg build/gcov -DACCEL_COVERAGE=gcc
    ctest --test-dir build/gcov --output-on-failure
    mkdir -p "$OUT/coverage/gcc"
    gcovr -r . --filter 'components/.*/src/' --exclude '.*hal_host.c' \
        --txt "$OUT/coverage/gcc/summary.txt" \
        --html-details "$OUT/coverage/gcc/index.html" \
        --json-summary "$OUT/coverage/gcc/summary.json" build/gcov
    cat "$OUT/coverage/gcc/summary.txt"
}

lane_llvm() {
    CC=clang CXX=clang++ cfg build/llvm -DACCEL_COVERAGE=llvm
    rm -f build/llvm/*.profraw
    LLVM_PROFILE_FILE="$PWD/build/llvm/%p.profraw" ctest --test-dir build/llvm --output-on-failure
    llvm-profdata merge -sparse build/llvm/*.profraw -o build/llvm/all.profdata
    mkdir -p "$OUT/coverage/llvm"
    local objs=()
    for b in test_comm test_control test_driver test_host test_integration hwtest_host; do
        f=$(find build/llvm -name "$b" -type f -perm -u+x | head -1)
        [ -n "$f" ] && objs+=(-object "$f")
    done
    local first=${objs[1]}
    llvm-cov report "$first" "${objs[@]:2}" -instr-profile=build/llvm/all.profdata \
        -ignore-filename-regex='(tests|test_|hal_host|/usr/)' | tee "$OUT/coverage/llvm/summary.txt"
    llvm-cov show "$first" "${objs[@]:2}" -instr-profile=build/llvm/all.profdata \
        -ignore-filename-regex='(tests|test_|hal_host|/usr/)' -format=html \
        -output-dir="$OUT/coverage/llvm/html" >/dev/null
}

SRC_C='components/*/src/*.c'
lane_tidy() {
    cmake -S . -B build/tidy -G Ninja -DCMAKE_EXPORT_COMPILE_COMMANDS=ON >/dev/null
    # shellcheck disable=SC2086
    clang-tidy -p build/tidy --quiet --warnings-as-errors='*' \
        -checks='clang-analyzer-*,bugprone-*,-bugprone-easily-swappable-parameters,-bugprone-reserved-identifier,-clang-analyzer-security.insecureAPI.DeprecatedOrUnsafeBufferHandling' \
        components/comm-fw/src/*.c components/control-fw/src/*.c components/driver-if/src/*.c
}

lane_cppcheck() {
    cppcheck --error-exitcode=1 --enable=warning,performance,portability --inline-suppr \
        --suppress=missingIncludeSystem -I components/comm-fw/include -I components/control-fw/include \
        -I components/driver-if/include -q \
        components/comm-fw/src components/control-fw/src components/driver-if/src components/host-os-layer/src
}

lane_qemu() {
    set -o pipefail
    make -s fw
    python3 tools/qemu_run.py build/qemu/hwtest.elf --timeout 20 --capture "$OUT/hwtest.log" | grep -v "^\[fw\]"
}

# the same firmware and tests for two CPUs, each built by GCC and by Clang with LLD
lane_matrix() {
    local t c d
    for t in arm riscv; do for c in gcc clang; do
        d=build/matrix/$t-$c
        make -s fw TARGET=$t TOOLCHAIN=$c BUILD=$d >/dev/null
        printf '%-12s ' "$t-$c"
        python3 tools/qemu_run.py $d/hwtest.elf --timeout 20 --capture "$OUT/hwtest-$t-$c.log" | grep -E 'FAIL|HWTEST:'
    done; done
    llvm-size build/matrix/*/hwtest.elf
}

lane_perf() {
    cfg build/perf -DCMAKE_BUILD_TYPE=Release
    mkdir -p "$OUT/perf"
    python3 tools/perf.py run build/perf/bench_kernels "$OUT/perf/kernels.json"
    if [ -f ci/perf-baseline.json ]; then python3 tools/perf.py diff ci/perf-baseline.json "$OUT/perf/kernels.json" --max-pct "${PERF_MAX_PCT:-60}"; fi
    cat "$OUT/perf/kernels.json"
}

lane_modules() { tools/check_modules.sh; }
lane_api() { python3 tools/sdk.py api-check; }

case "${1:-all}" in
    unit) lane_unit ;; asan) lane_asan ;; tsan) lane_tsan ;; gcov) lane_gcov ;;
    llvm) lane_llvm ;; api) lane_api ;; modules) lane_modules ;; tidy) lane_tidy ;; cppcheck) lane_cppcheck ;; qemu) lane_qemu ;; matrix) lane_matrix ;; perf) lane_perf ;;
    all) for l in api modules unit asan tsan gcov llvm tidy cppcheck qemu matrix perf; do echo "=== lane: $l"; "lane_$l"; done ;;
    *) echo "unknown lane: $1" >&2; exit 2 ;;
esac
