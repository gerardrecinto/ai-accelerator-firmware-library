// SPDX-License-Identifier: Apache-2.0
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include "api.h"
static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)
int main(void)
{
    node_t c = { 3, NULL }, b = { 2, &c }, a = { 1, &b };
    CHECK(sum_list(&a) == 6);
    CHECK(sum_list(NULL) == 0);                                  /* segfault until fixed */
    char small[8];
    format_name(small, sizeof small, "accelerator-0");           /* stack buffer overflow until fixed */
    CHECK(strcmp(small, "dev-acc") == 0);
    char roomy[32];
    format_name(roomy, sizeof roomy, "npu");
    CHECK(strcmp(roomy, "dev-npu") == 0);
    CHECK(clamp_add(1, 2) == 3);
    CHECK(clamp_add(INT_MAX, 1) == INT_MAX);                     /* signed overflow is undefined behavior */
    CHECK(clamp_add(INT_MIN, -1) == INT_MIN);
    if (!fails) printf("all checks passed\n");
    return fails ? 1 : 0;
}
