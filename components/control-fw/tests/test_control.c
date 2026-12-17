// SPDX-License-Identifier: Apache-2.0
#include <setjmp.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <cmocka.h>
#include "accel/ctrlfw.h"
#include "accel/model.h"

static accel_regs_t regs;
static accel_model_t hw;

static void tick(int n)
{
    while (n--)
        accel_model_tick(&hw);
}

static int setup(void **s)
{
    (void)s;
    accel_model_init(&hw, &regs, NULL, NULL);
    return 0;
}

static void good_bringup(void)
{
    regs.ctrl = CTRL_RESET;
    tick(1);
    regs.ctrl = 0;
    tick(4);
    regs.ctrl = CTRL_ENABLE;
    tick(2);
}

static void test_field_macros(void **s)
{
    (void)s;
    uint32_t r = 0;
    r = FIELD_SET(r, 8, 0xFF, 0x21);
    assert_int_equal(r, 0x2100);
    assert_int_equal(FIELD_GET(r, 8, 0xFF), 0x21);
    r = FIELD_SET(r, 8, 0xFF, 0x12); /* overwrite, no leftover bits */
    assert_int_equal(r, 0x1200);
    assert_int_equal(FIELD_SET(0xFFFFFFFFu, 4, 0xF, 0), 0xFFFFFF0Fu);
}

static void test_reset_sequence(void **s)
{
    (void)s;
    good_bringup();
    assert_true(regs.status & ST_READY);
    assert_false(regs.status & ST_ERROR);
    assert_int_equal(regs.id, ACCEL_ID_VALUE);
}

static void test_enable_during_reset_is_bad_init(void **s)
{
    (void)s;
    regs.ctrl = CTRL_RESET;
    tick(1);
    regs.ctrl = CTRL_ENABLE; /* reset released and enabled in the same breath */
    tick(2);
    assert_true(regs.status & ST_ERROR);
    assert_int_equal(ST_ERR_CODE(regs.status), ERR_BAD_INIT);
}

static void test_error_codes_survive_status_register(void **s)
{
    (void)s;
    /* every code the device can report must come back unchanged */
    good_bringup();
    regs.fault_inject = FI_DMA_ERR;
    int8_t *m = (int8_t *)hw.dev_mem;
    memset(m, 3, 16);
    regs.cmd_op = OP_RELU;
    regs.in_off = 0;
    regs.in_len = 16;
    regs.out_off = 64;
    regs.out_len = 16;
    regs.ctrl |= CTRL_START;
    tick(8);
    assert_true(regs.status & ST_ERROR);
    assert_int_equal(ST_ERR_CODE(regs.status), ERR_DMA);
}

static void test_relu_job(void **s)
{
    (void)s;
    good_bringup();
    int8_t *m = (int8_t *)hw.dev_mem;
    for (int i = 0; i < 16; i++)
        m[i] = (int8_t)(i - 8);
    regs.cmd_op = OP_RELU;
    regs.in_len = 16;
    regs.in_off = 0;
    regs.out_off = 64;
    regs.out_len = 16;
    regs.ctrl |= CTRL_START;
    tick(8);
    assert_true(regs.status & ST_DONE);
    for (int i = 0; i < 16; i++)
        assert_int_equal(m[64 + i], i < 8 ? 0 : i - 8);
}

static void test_bad_command_rejected(void **s)
{
    (void)s;
    good_bringup();
    regs.cmd_op = OP_MATVEC;
    regs.in_len = 16;
    regs.in_off = 0;
    regs.w_off = ACCEL_DEVMEM_SIZE - 8; /* weights run off the end of device memory */
    regs.out_off = 0;
    regs.out_len = 16;
    regs.ctrl |= CTRL_START;
    tick(2);
    assert_int_equal(ST_ERR_CODE(regs.status), ERR_BAD_CMD);
}

static void test_reference_math(void **s)
{
    (void)s;
    int8_t a[4] = { 1, -2, 3, 4 }, b[4] = { 5, 6, -7, 8 }, o[4];
    assert_int_equal(accel_ref_dot(a, b, 4), 5 - 12 - 21 + 32);
    accel_ref_relu(a, 4, o);
    assert_int_equal(o[1], 0);
    int8_t w[6] = { 1, 1, 1, 2, 2, 2 }, x[3] = { 1, 2, 3 };
    int32_t out[2];
    accel_ref_matvec(w, x, 2, 3, out);
    assert_int_equal(out[0], 6);
    assert_int_equal(out[1], 12);
}

static void test_watchdog_expires_without_kicks(void **s)
{
    (void)s;
    good_bringup();
    regs.wdt_load = 10;
    tick(1);
    tick(11);
    assert_true(regs.status & ST_ERROR);
    assert_int_equal(ST_ERR_CODE(regs.status), ERR_WDT);
}

static void test_fw_boot_states(void **s)
{
    (void)s;
    static ctrlfw_t fw;
    static accel_queue_t cq, cmdq;
    static uint8_t a[128], b[128];
    accel_cmdq_init(&cmdq, a, 128);
    accel_cmdq_init(&cq, b, 128);
    assert_int_equal(ctrlfw_boot(&fw, &hw, &cmdq, &cq, 0), BOOT_OK);
    assert_int_equal(fw.state, FW_IDLE);
    assert_int_equal(regs.wdt_load, CTRLFW_WDT_TICKS);
    assert_string_equal(ctrlfw_state_name(FW_FAULT), "FAULT");
    assert_string_equal(ctrlfw_state_name((fw_state_t)9), "?");
    regs.id = 0; /* wrong silicon */
    assert_int_equal(ctrlfw_boot(&fw, &hw, &cmdq, &cq, 0), BOOT_ERR_ID);
}

int main(void)
{
    const struct CMUnitTest t[] = {
        cmocka_unit_test_setup(test_field_macros, setup),
        cmocka_unit_test_setup(test_reset_sequence, setup),
        cmocka_unit_test_setup(test_enable_during_reset_is_bad_init, setup),
        cmocka_unit_test_setup(test_error_codes_survive_status_register, setup),
        cmocka_unit_test_setup(test_relu_job, setup),
        cmocka_unit_test_setup(test_bad_command_rejected, setup),
        cmocka_unit_test_setup(test_reference_math, setup),
        cmocka_unit_test_setup(test_watchdog_expires_without_kicks, setup),
        cmocka_unit_test_setup(test_fw_boot_states, setup),
    };
    return cmocka_run_group_tests(t, NULL, NULL);
}
