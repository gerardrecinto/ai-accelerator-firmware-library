// SPDX-License-Identifier: Apache-2.0
#include <setjmp.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <cmocka.h>
#include "accel/dma.h"
#include "accel/frame.h"
#include "accel/queues.h"
#include "accel/ringbuf.h"

static void test_rb_rejects_bad_size(void **s)
{
    (void)s;
    uint8_t b[24];
    rb_t rb;
    assert_int_equal(rb_init(&rb, b, 24), -1);
    assert_int_equal(rb_init(&rb, b, 0), -1);
    assert_int_equal(rb_init(&rb, NULL, 16), -1);
    assert_int_equal(rb_init(&rb, b, 16), 0);
}

static void test_rb_wraps_with_odd_sizes(void **s)
{
    (void)s;
    uint8_t *store = malloc(16); /* exact heap size so ASan sees any overrun */
    rb_t rb;
    rb_init(&rb, store, 16);
    uint8_t in[7], out[7];
    for (int round = 0; round < 50; round++) {
        for (int i = 0; i < 7; i++)
            in[i] = (uint8_t)(round * 7 + i);
        assert_true(rb_write(&rb, in, 7));
        assert_true(rb_read(&rb, out, 7));
        assert_memory_equal(in, out, 7);
    }
    free(store);
}

static void test_rb_full_and_empty(void **s)
{
    (void)s;
    uint8_t store[8];
    uint8_t d[8] = { 1, 2, 3, 4, 5, 6, 7, 8 }, o[8];
    rb_t rb;
    rb_init(&rb, store, 8);
    assert_int_equal(rb_used(&rb), 0);
    assert_false(rb_read(&rb, o, 1));
    assert_true(rb_write(&rb, d, 8));
    assert_int_equal(rb_free(&rb), 0);
    assert_false(rb_write(&rb, d, 1));
    assert_true(rb_read(&rb, o, 8));
    assert_memory_equal(d, o, 8);
}

static void test_rb_counter_wraparound(void **s)
{
    (void)s;
    uint8_t store[8];
    rb_t rb;
    rb_init(&rb, store, 8);
    rb.head = rb.tail = 0xFFFFFFFCu; /* counters about to wrap at 2^32 */
    uint8_t d[6] = { 9, 8, 7, 6, 5, 4 }, o[6];
    assert_true(rb_write(&rb, d, 6));
    assert_int_equal(rb_used(&rb), 6);
    assert_true(rb_read(&rb, o, 6));
    assert_memory_equal(d, o, 6);
}

static void test_cmdq_roundtrip_and_drop(void **s)
{
    (void)s;
    uint8_t store[64];
    accel_queue_t q;
    accel_cmdq_init(&q, store, 64);
    accel_cmd_t c = { 1, 2, 3, 4, 5, 6, 7, 8 }, r;
    assert_true(accel_cmdq_push(&q, &c));
    assert_true(accel_cmdq_push(&q, &c));
    assert_false(accel_cmdq_push(&q, &c)); /* 32 byte entries, 64 byte ring */
    assert_int_equal(q.dropped, 1);
    assert_true(accel_cmdq_pop(&q, &r));
    assert_memory_equal(&c, &r, sizeof c);
}

static void test_crc_known_vector(void **s)
{
    (void)s;
    assert_int_equal(crc16_ccitt((const uint8_t *)"123456789", 9, 0xFFFF), 0x29B1);
}

static void test_frame_roundtrip_with_sof_in_payload(void **s)
{
    (void)s;
    uint8_t payload[6] = { 0x7E, 1, 0x7E, 2, 3, 0x7E }, buf[32];
    uint32_t n = frame_encode(0xC0, payload, 6, buf, sizeof buf);
    assert_int_equal(n, 11);
    frame_dec_t d;
    frame_dec_init(&d);
    frame_result_t r = FRAME_NONE;
    for (uint32_t i = 0; i < n; i++)
        r = frame_dec_feed(&d, buf[i]);
    assert_int_equal(r, FRAME_OK);
    assert_int_equal(d.type, 0xC0);
    assert_int_equal(d.len, 6);
    assert_memory_equal(d.payload, payload, 6);
}

static void test_frame_detects_corruption(void **s)
{
    (void)s;
    uint8_t payload[4] = { 1, 2, 3, 4 }, buf[16];
    uint32_t n = frame_encode(1, payload, 4, buf, sizeof buf);
    buf[4] ^= 0x10; /* flip a payload bit */
    frame_dec_t d;
    frame_dec_init(&d);
    frame_result_t r = FRAME_NONE;
    for (uint32_t i = 0; i < n; i++)
        r = frame_dec_feed(&d, buf[i]);
    assert_int_equal(r, FRAME_BAD_CRC);
    assert_int_equal(frame_encode(1, payload, 4, buf, 8), 0); /* too small */
}

static void test_dma_copy_and_ranges(void **s)
{
    (void)s;
    uint8_t dev[128], host[100], back[100];
    for (int i = 0; i < 100; i++)
        host[i] = (uint8_t)i;
    dma_t d;
    dma_init(&d, 32);
    assert_int_equal(dma_to_device(&d, dev, sizeof dev, 8, host, 100), 0);
    assert_int_equal(dma_run(&d), 4); /* 100 bytes at 32 per tick */
    assert_int_equal(d.state, DMA_DONE);
    assert_int_equal(dma_from_device(&d, back, dev, sizeof dev, 8, 100), 0);
    dma_run(&d);
    assert_memory_equal(host, back, 100);
    /* offset + len would wrap a uint32 if added naively */
    assert_int_equal(dma_to_device(&d, dev, sizeof dev, 0xFFFFFFF0u, host, 32), -1);
    assert_int_equal(d.state, DMA_ERR_RANGE);
    assert_int_equal(dma_to_device(&d, dev, sizeof dev, 100, host, 40), -1);
}

static void test_dma_bus_error(void **s)
{
    (void)s;
    uint8_t dev[64], host[64] = { 0 };
    dma_t d;
    dma_init(&d, 16);
    d.inject_bus_error = 1;
    dma_to_device(&d, dev, sizeof dev, 0, host, 64);
    dma_run(&d);
    assert_int_equal(d.state, DMA_ERR_BUS);
}

int main(void)
{
    const struct CMUnitTest t[] = {
        cmocka_unit_test(test_rb_rejects_bad_size),
        cmocka_unit_test(test_rb_wraps_with_odd_sizes),
        cmocka_unit_test(test_rb_full_and_empty),
        cmocka_unit_test(test_rb_counter_wraparound),
        cmocka_unit_test(test_cmdq_roundtrip_and_drop),
        cmocka_unit_test(test_crc_known_vector),
        cmocka_unit_test(test_frame_roundtrip_with_sof_in_payload),
        cmocka_unit_test(test_frame_detects_corruption),
        cmocka_unit_test(test_dma_copy_and_ranges),
        cmocka_unit_test(test_dma_bus_error),
    };
    return cmocka_run_group_tests(t, NULL, NULL);
}
