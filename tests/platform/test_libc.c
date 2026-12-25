// SPDX-License-Identifier: Apache-2.0
/* Host tests for the small C library of the RISC-V target. The functions get an
 * fw_ prefix here so they do not replace the real ones. */
#include <setjmp.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <cmocka.h>

#define HEAP 4096
static _Alignas(8) uint8_t g_heap[HEAP];
#define _heap_start g_heap
#define _heap_end (g_heap + HEAP)
#define ACCEL_LIBC_HOST_TEST
#define memcpy fw_memcpy
#define memset fw_memset
#define memcmp fw_memcmp
#define malloc fw_malloc
#define calloc fw_calloc
#define free fw_free
#include "../../platform/common/libc/libc.c"
#undef memcpy
#undef memset
#undef memcmp

static void test_mem_functions_match_the_real_ones(void **s)
{
    (void)s;
    uint8_t a[64], b[64], c[64];
    for (size_t n = 0; n < sizeof a; n++) {
        for (size_t i = 0; i < sizeof a; i++)
            a[i] = (uint8_t)(i * 37 + n);
        memset(b, 0xEE, sizeof b);
        memset(c, 0xEE, sizeof c);
        assert_ptr_equal(fw_memcpy(b, a, n), b);
        memcpy(c, a, n);
        assert_memory_equal(b, c, sizeof b); /* also shows nothing past n was written */
        fw_memset(b, 0x1A5, n);
        memset(c, 0xA5, n);
        assert_memory_equal(b, c, sizeof b);
    }
}

static void test_memcmp_compares_unsigned_bytes(void **s)
{
    (void)s;
    const uint8_t low[] = { 1, 0x7F }, high[] = { 1, 0x80 };
    assert_true(fw_memcmp(low, high, 2) < 0);
    assert_true(fw_memcmp(high, low, 2) > 0);
    assert_int_equal(fw_memcmp(low, high, 1), 0);
    assert_int_equal(fw_memcmp(low, high, 0), 0);
}

static void test_blocks_are_aligned_and_do_not_overlap(void **s)
{
    (void)s;
    uint8_t *a = fw_malloc(3), *b = fw_malloc(5);
    assert_int_equal((uintptr_t)a % 8, 0);
    assert_int_equal((uintptr_t)b % 8, 0);
    assert_true(b >= a + 3);
    fw_free(a);
    fw_free(b);
}

static void test_malloc_says_no_when_it_does_not_fit(void **s)
{
    (void)s;
    assert_null(fw_malloc(HEAP + 1));
    assert_null(fw_malloc(SIZE_MAX)); /* rounding up must not wrap to 0 */
    assert_null(fw_calloc(SIZE_MAX / 2 + 2, 2)); /* the product wraps to 2 */
    void *all = fw_malloc(HEAP);
    assert_non_null(all);
    assert_null(fw_malloc(1));
    fw_free(all);
}

static void test_memory_comes_back_when_every_block_is_freed(void **s)
{
    (void)s;
    uint8_t *a = fw_malloc(HEAP / 2), *b = fw_malloc(HEAP / 2);
    assert_non_null(a);
    assert_non_null(b);
    memset(a, 0xFF, HEAP / 2);
    fw_free(a);
    assert_null(fw_malloc(8)); /* b is still in use */
    fw_free(NULL);
    assert_null(fw_malloc(8));
    fw_free(b);
    uint8_t *c = fw_calloc(HEAP / 4, 4);
    assert_ptr_equal(c, a);
    for (size_t i = 0; i < HEAP; i++)
        assert_int_equal(c[i], 0);
    fw_free(c);
}

int main(void)
{
    const struct CMUnitTest t[] = {
        cmocka_unit_test(test_mem_functions_match_the_real_ones),
        cmocka_unit_test(test_memcmp_compares_unsigned_bytes),
        cmocka_unit_test(test_blocks_are_aligned_and_do_not_overlap),
        cmocka_unit_test(test_malloc_says_no_when_it_does_not_fit),
        cmocka_unit_test(test_memory_comes_back_when_every_block_is_freed),
    };
    return cmocka_run_group_tests(t, NULL, NULL);
}
