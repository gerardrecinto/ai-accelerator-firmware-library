// SPDX-License-Identifier: Apache-2.0
// devmgr: tiny CLI that drives the simulated accelerator through the C++ layer.
#include "accel/host.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>

using namespace accel_host;

static void usage()
{
    std::puts("usage: devmgr [--jobs N] [--inject hang|dma|badresult] [--irq]\n"
              "  runs N matvec jobs on the simulated device and prints one line per result");
}

int main(int argc, char **argv)
{
    int jobs = 8;
    uint32_t inject = 0;
    bool irq = false;
    for (int i = 1; i < argc; i++) {
        if (!std::strcmp(argv[i], "--jobs") && i + 1 < argc) {
            jobs = std::atoi(argv[++i]);
        } else if (!std::strcmp(argv[i], "--irq")) {
            irq = true;
        } else if (!std::strcmp(argv[i], "--inject") && i + 1 < argc) {
            const char *w = argv[++i];
            inject = !std::strcmp(w, "hang") ? FI_HANG
                     : !std::strcmp(w, "dma") ? FI_DMA_ERR
                     : !std::strcmp(w, "badresult") ? FI_BAD_RESULT : 0;
            if (!inject) { usage(); return 2; }
        } else {
            usage();
            return std::strcmp(argv[i], "--help") ? 2 : 0;
        }
    }
    if (jobs < 1 || jobs > 1000) { usage(); return 2; }

    DeviceManager mgr(irq);
    for (int i = 0; i < jobs; i++) {
        Request r;
        r.kind = Request::Kind::Matvec;
        r.rows = 4;
        for (int k = 0; k < 16; k++) r.a.push_back(static_cast<int8_t>((k + i) % 7 - 3));
        for (int k = 0; k < 64; k++) r.b.push_back(static_cast<int8_t>((k * 3 + i) % 11 - 5));
        if (i == jobs / 2) r.inject = inject; // fault lands in the middle of the run
        mgr.submit(std::move(r));
    }
    if (!mgr.wait_for(static_cast<size_t>(jobs), std::chrono::seconds(30))) {
        std::fputs("timed out waiting for results\n", stderr);
        return 1;
    }
    std::map<uint64_t, Result> sorted;
    for (auto &r : mgr.results()) sorted[r.id] = r;
    int bad = 0;
    for (auto &kv : sorted) {
        const Result &r = kv.second;
        std::printf("job %2llu  %-16s", (unsigned long long)r.id, accel_strerror(r.status));
        for (int32_t v : r.values) std::printf(" %d", v);
        std::printf("\n");
        bad += r.status != ACCEL_OK;
    }
    std::printf("%d ok, %d failed\n", jobs - bad, bad);
    return 0;
}
