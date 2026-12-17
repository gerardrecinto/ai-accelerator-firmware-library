// SPDX-License-Identifier: Apache-2.0
/* Times relu and matvec jobs through the driver and prints build-board perf JSON.
 * The engine is a model running on the host CPU: these numbers say whether a patch made
 * the driver and firmware path slower, not how fast any real accelerator is. */
#define _POSIX_C_SOURCE 200809L
#include "accel/driver.h"
#include "accel/model.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define BATCH 100

static double now_ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec * 1e3 + (double)t.tv_nsec / 1e6;
}

static int cmp(const void *a, const void *b)
{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static int run_job(accel_dev_t *d, int matvec, uint32_t a, uint32_t b)
{
    int8_t in[256], w[16 * 32];
    int32_t out32[16];
    int8_t out8[256];
    for (uint32_t i = 0; i < sizeof in; i++)
        in[i] = (int8_t)((i * 7u % 61u) - 30);
    for (uint32_t i = 0; i < sizeof w; i++)
        w[i] = (int8_t)((i * 5u % 53u) - 26);
    accel_job_t j;
    if (matvec)
        j = (accel_job_t){ OP_MATVEC, in, b, w, a * b, out32, a * 4 };
    else
        j = (accel_job_t){ OP_RELU, in, a, NULL, 0, out8, a };
    return accel_run(d, &j) == ACCEL_OK;
}

static void bench(accel_dev_t *d, const char *name, int matvec, uint32_t a, uint32_t b, int runs, int *first)
{
    double *t = malloc((size_t)runs * sizeof *t);
    if (!t)
        exit(2);
    for (int i = 0; i < 5; i++)
        run_job(d, matvec, a, b);
    for (int i = 0; i < runs; i++) {
        double s = now_ms();
        for (int k = 0; k < BATCH; k++) {
            if (!run_job(d, matvec, a, b)) {
                fprintf(stderr, "job failed: %s\n", name);
                exit(1);
            }
        }
        t[i] = (now_ms() - s) / BATCH; /* one sample is the mean of BATCH jobs, the clock is too coarse for one */
    }
    qsort(t, (size_t)runs, sizeof *t, cmp);
    double p50 = t[runs / 2], p95 = t[(int)((runs - 1) * 0.95)];
    printf("%s    {\"model\": \"%s\", \"framework\": \"accel-sim-host\", \"p50_ms\": %.6f, \"p95_ms\": %.6f, \"throughput\": %.1f}",
           *first ? "" : ",\n", name, p50, p95, p50 > 0 ? 1000.0 / p50 : 0.0);
    *first = 0;
    free(t);
}

int main(int argc, char **argv)
{
    int runs = argc > 1 ? atoi(argv[1]) : 500;
    if (runs < 20)
        runs = 20;
    accel_cfg_t cfg = { 0 };
    accel_dev_t *d = NULL;
    if (accel_dev_open(&d, &cfg) != ACCEL_OK)
        return 2;
    int first = 1;
    printf("{\n  \"results\": [\n");
    bench(d, "relu-64", 0, 64, 0, runs, &first);
    bench(d, "relu-256", 0, 256, 0, runs, &first);
    bench(d, "matvec-8x16", 1, 8, 16, runs, &first);
    bench(d, "matvec-16x32", 1, 16, 32, runs, &first);
    printf("\n  ]\n}\n");
    accel_dev_close(d);
    return 0;
}
