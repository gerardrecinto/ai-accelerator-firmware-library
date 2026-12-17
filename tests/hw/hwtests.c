// SPDX-License-Identifier: Apache-2.0
#include "hwtests.h"
#include "accel/driver.h"
#include "accel/model.h"
#include "accel_hal.h"
#include <string.h>

static int g_run, g_fail;

static void check(const char *name, int ok)
{
    g_run++;
    if (!ok)
        g_fail++;
    hal_puts(ok ? "[PASS] " : "[FAIL] ");
    hal_puts(name);
    hal_puts("\n");
}

#ifdef ACCEL_TARGET_MMIO
/* on target the register block sits at a fixed address from the linker script */
#define TEST_REGS ((accel_regs_t *)ACCEL_TARGET_MMIO)
#else
#define TEST_REGS NULL
#endif

static accel_dev_t *open_dev(int use_irq)
{
    accel_cfg_t cfg = { 0 };
    cfg.use_irq = use_irq;
    cfg.regs = TEST_REGS;
    accel_dev_t *d = NULL;
    if (accel_dev_open(&d, &cfg) != ACCEL_OK)
        return NULL;
    return d;
}

static void fill(int8_t *p, uint32_t n, int seed)
{
    for (uint32_t i = 0; i < n; i++)
        p[i] = (int8_t)(((i * 7u + (uint32_t)seed * 13u) % 61u) - 30);
}

static int run_relu(accel_dev_t *d, uint32_t n)
{
    int8_t in[256], out[256], ref[256];
    fill(in, n, (int)n);
    accel_ref_relu(in, n, ref);
    accel_job_t j = { OP_RELU, in, n, NULL, 0, out, n };
    return accel_run(d, &j) == ACCEL_OK && j.out_len == n && memcmp(out, ref, n) == 0;
}

static int run_matvec(accel_dev_t *d, uint32_t rows, uint32_t cols)
{
    int8_t w[16 * 32], x[32];
    int32_t out[16], ref[16];
    fill(w, rows * cols, 3);
    fill(x, cols, 5);
    accel_ref_matvec(w, x, rows, cols, ref);
    accel_job_t j = { OP_MATVEC, x, cols, w, rows * cols, out, rows * 4 };
    return accel_run(d, &j) == ACCEL_OK && j.out_len == rows * 4 &&
           memcmp(out, ref, rows * 4) == 0;
}

int hwtests_run(void)
{
    g_run = g_fail = 0;
    accel_dev_t *d;

    d = open_dev(0);
    check("open: reset, enable, ready, id", d != NULL);
    if (!d)
        return 1;

    check("relu 64 bytes (polling)", run_relu(d, 64));

    {
        int8_t v[64], out[4];
        int32_t got = 0;
        fill(v, 64, 9);
        accel_job_t j = { OP_DOT, v, 64, NULL, 0, out, 4 };
        int ok = accel_run(d, &j) == ACCEL_OK && j.out_len == 4;
        memcpy(&got, out, 4);
        check("dot product", ok && got == accel_ref_dot(v, v + 32, 32));
    }

    check("matvec 8x16", run_matvec(d, 8, 16));
    check("matvec 16x32", run_matvec(d, 16, 32));

    {
        int ok = 1;
        for (int i = 0; i < 40; i++)
            ok &= run_relu(d, (uint32_t)(5 + i * 5)); /* odd sizes wrap the queues */
        check("40 jobs of varying size", ok);
    }

    {
        int8_t in[8] = { 1, 2, 3, 4, 5, 6, 7, 8 }, out[8];
        accel_job_t j = { 99, in, 8, NULL, 0, out, 8 };
        check("invalid op rejected", accel_run(d, &j) == ACCEL_E_INVAL);
        check("device recovers after bad command", run_relu(d, 32));
    }

    accel_inject_fault(d, FI_HANG);
    {
        int8_t in[32], out[32];
        fill(in, 32, 1);
        accel_job_t j = { OP_RELU, in, 32, NULL, 0, out, 32 };
        check("hang gives timeout", accel_run(d, &j) == ACCEL_E_TIMEOUT);
        check("firmware counted the timeout", accel_fw_stats(d)->timeouts >= 1);
        check("device works after hang recovery", run_relu(d, 32));
    }

    accel_inject_fault(d, FI_DMA_ERR);
    {
        int8_t in[32], out[32];
        fill(in, 32, 2);
        accel_job_t j = { OP_RELU, in, 32, NULL, 0, out, 32 };
        check("device dma error maps to E_DMA", accel_run(d, &j) == ACCEL_E_DMA);
        check("err code is ERR_DMA", accel_last_err_code(d) == ERR_DMA);
        check("device works after dma error", run_relu(d, 32));
    }

    accel_inject_fault(d, FI_BAD_RESULT);
    check("bad result is caught by the golden check", !run_relu(d, 32));
    check("next job is clean again", run_relu(d, 32));

    accel_debug_stall_firmware(d, 1);
    accel_debug_step(d, CTRLFW_WDT_TICKS + 20);
    check("watchdog fires when firmware stalls", accel_fw_state(d) == FW_FAULT || accel_fw_stats(d)->wdt_resets >= 1);
    accel_debug_stall_firmware(d, 0);
    check("recover after watchdog", accel_dev_recover(d) == ACCEL_OK);
    check("watchdog recovery counted", accel_fw_stats(d)->boots >= 2);
    check("device works after watchdog", run_relu(d, 32));

    {
        int8_t in[32], out[32];
        fill(in, 32, 4);
        accel_debug_dma_bus_error(d);
        accel_job_t j = { OP_RELU, in, 32, NULL, 0, out, 32 };
        check("host dma bus error reported", accel_run(d, &j) == ACCEL_E_DMA);
        check("device works after host dma error", run_relu(d, 32));
    }
    accel_dev_close(d);

    d = open_dev(1);
    check("open in irq mode", d != NULL);
    if (d) {
        check("relu via irq completion", run_relu(d, 48));
        check("matvec via irq completion", run_matvec(d, 8, 16));
        accel_dev_close(d);
    }

    hal_puts("HWTEST: ");
    hal_put_u32((uint32_t)(g_run - g_fail));
    hal_puts("/");
    hal_put_u32((uint32_t)g_run);
    hal_puts(" passed\n");
    return g_fail;
}
