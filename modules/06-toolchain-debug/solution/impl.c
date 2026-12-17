// SPDX-License-Identifier: Apache-2.0
#include <string.h>
#include <limits.h>
#include "../api.h"

int sum_list(const node_t *head)
{
    int total = 0;
    for (const node_t *n = head; n; n = n->next)
        total += n->value;
    return total;
}

void format_name(char *out, size_t cap, const char *name)
{
    if (cap == 0)
        return;
    size_t used = 0;
    const char *prefix = "dev-";
    for (; *prefix && used + 1 < cap; prefix++)
        out[used++] = *prefix;
    for (; *name && used + 1 < cap; name++)
        out[used++] = *name;
    out[used] = 0;
}

int clamp_add(int a, int b)
{
    if (b > 0 && a > INT_MAX - b)       /* test before adding: no overflow ever happens */
        return INT_MAX;
    if (b < 0 && a < INT_MIN - b)
        return INT_MIN;
    return a + b;
}
