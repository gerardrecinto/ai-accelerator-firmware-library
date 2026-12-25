// SPDX-License-Identifier: Apache-2.0
#include <setjmp.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <cmocka.h>
#include "accel/driver.h"
#include "accel/model.h"
#include "accel_hal.h"

static void test_open_close_and_abi(void **s)
{
    (void)s;
    accel_dev_t *d = NULL;
    assert_int_equal(accel_dev_open(&d, NULL), ACCEL_OK);
    assert_non_null(d);
    assert_int_equal(accel_fw_state(d), FW_IDLE);
    accel_dev_close(d);
    accel_dev_close(NULL); /* must be safe */
    assert_int_equal(accel_driver_abi(), ACCEL_DRIVER_ABI);
    assert_int_equal(accel_dev_open(NULL, NULL), ACCEL_E_INVAL);
}

static void test_job_validation(void **s)
{
    (void)s;
    accel_dev_t *d;
    accel_dev_open(&d, NULL);
    int8_t in[8] = { 0 }, out[8];
    accel_job_t j = { OP_RELU, in, 0, NULL, 0, out, 8 };
    assert_int_equal(accel_run(d, &j), ACCEL_E_INVAL); /* empty input */
    accel_job_t m = { OP_MATVEC, in, 8, NULL, 0, out, 8 };
    assert_int_equal(accel_run(d, &m), ACCEL_E_INVAL); /* matvec without weights */
    assert_int_equal(accel_run(d, NULL), ACCEL_E_INVAL);
    accel_job_t big = { OP_RELU, in, 8, NULL, 0, out, ACCEL_DEVMEM_SIZE };
    assert_int_equal(accel_run(d, &big), ACCEL_E_NOMEM);
    accel_dev_close(d);
}

static void test_each_op_matches_reference(void **s)
{
    (void)s;
    accel_cfg_t cfg = { 0 };
    for (int irq = 0; irq < 2; irq++) {
        cfg.use_irq = irq;
        accel_dev_t *d;
        assert_int_equal(accel_dev_open(&d, &cfg), ACCEL_OK);
        int8_t x[16], w[4 * 16], r[16];
        int32_t out[4], ref[4];
        for (int i = 0; i < 16; i++)
            x[i] = (int8_t)(i * 3 - 20);
        for (int i = 0; i < 64; i++)
            w[i] = (int8_t)(i % 9 - 4);
        accel_ref_matvec(w, x, 4, 16, ref);
        accel_job_t j = { OP_MATVEC, x, 16, w, 64, out, 16 };
        assert_int_equal(accel_run(d, &j), ACCEL_OK);
        assert_memory_equal(out, ref, 16);
        accel_job_t jr = { OP_RELU, x, 16, NULL, 0, r, 16 };
        assert_int_equal(accel_run(d, &jr), ACCEL_OK);
        assert_int_equal(r[0], 0);
        assert_int_equal(r[15], 25);
        accel_dev_close(d);
    }
}

static void count_irq(void *n)
{
    ++*(int *)n;
}

static void test_device_at_fixed_address_uses_the_irq_line(void **s)
{
    (void)s;
    static accel_regs_t regs;
    accel_cfg_t cfg = { .use_irq = 1, .regs = &regs };
    accel_dev_t *d;
    int8_t in[4] = { -1, 2, -3, 4 }, out[4];
    accel_job_t j = { OP_RELU, in, 4, NULL, 0, out, 4 };
    assert_int_equal(accel_dev_open(&d, &cfg), ACCEL_OK);
    assert_int_equal(accel_run(d, &j), ACCEL_OK);

    /* take the line away: the interrupt lands here, so the job cannot finish */
    int irqs = 0;
    hal_irq_set_handler(count_irq, &irqs);
    assert_int_equal(accel_run(d, &j), ACCEL_E_TIMEOUT);
    assert_int_equal(irqs, 1);
    accel_dev_close(d);
}

static void test_fault_mapping_and_recovery(void **s)
{
    (void)s;
    accel_dev_t *d;
    accel_dev_open(&d, NULL);
    int8_t in[16] = { 1, 2, 3 }, out[16];
    accel_job_t j = { OP_RELU, in, 16, NULL, 0, out, 16 };
    accel_inject_fault(d, FI_DMA_ERR);
    assert_int_equal(accel_run(d, &j), ACCEL_E_DMA);
    assert_int_equal(accel_last_err_code(d), ERR_DMA);
    j.out_len = 16;
    assert_int_equal(accel_run(d, &j), ACCEL_OK);
    accel_inject_fault(d, FI_HANG);
    j.out_len = 16;
    assert_int_equal(accel_run(d, &j), ACCEL_E_TIMEOUT);
    j.out_len = 16;
    assert_int_equal(accel_run(d, &j), ACCEL_OK);
    accel_dev_close(d);
}

static void test_strerror(void **s)
{
    (void)s;
    assert_string_equal(accel_strerror(ACCEL_OK), "ok");
    assert_string_equal(accel_strerror(ACCEL_E_TIMEOUT), "timeout");
    assert_string_equal(accel_strerror((accel_status_t)-99), "unknown");
}

int main(void)
{
    const struct CMUnitTest t[] = {
        cmocka_unit_test(test_open_close_and_abi),
        cmocka_unit_test(test_job_validation),
        cmocka_unit_test(test_each_op_matches_reference),
        cmocka_unit_test(test_device_at_fixed_address_uses_the_irq_line),
        cmocka_unit_test(test_fault_mapping_and_recovery),
        cmocka_unit_test(test_strerror),
    };
    return cmocka_run_group_tests(t, NULL, NULL);
}
