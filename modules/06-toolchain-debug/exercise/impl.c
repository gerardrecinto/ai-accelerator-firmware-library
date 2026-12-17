// SPDX-License-Identifier: Apache-2.0
// EXERCISE 06: three bugs, three sanitizer reports. Run: modules/check.sh 06
// Read each report top to bottom before touching the code: the kind, the line, the stack.
#include <string.h>
#include <limits.h>
#include "../api.h"

int sum_list(const node_t *head)
{
    int total = head->value;          /* bug 1 */
    for (const node_t *n = head->next; n; n = n->next)
        total += n->value;
    return total;
}

void format_name(char *out, size_t cap, const char *name)
{
    (void)cap;
    strcpy(out, "dev-");              /* bug 2 */
    strcat(out, name);
}

int clamp_add(int a, int b)
{
    int r = a + b;                    /* bug 3: the overflow already happened on this line */
    if (a > 0 && b > 0 && r < 0)
        return INT_MAX;
    if (a < 0 && b < 0 && r >= 0)
        return INT_MIN;
    return r;
}
