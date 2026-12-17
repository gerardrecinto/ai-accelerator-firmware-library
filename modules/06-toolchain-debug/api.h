// SPDX-License-Identifier: Apache-2.0
#ifndef M06_API_H
#define M06_API_H
#include <stddef.h>
typedef struct node { int value; struct node *next; } node_t;
int sum_list(const node_t *head);                          /* empty list (NULL) sums to 0 */
void format_name(char *out, size_t cap, const char *name); /* "dev-" + name, cut to fit, always NUL terminated */
int clamp_add(int a, int b);                               /* a + b, saturating at INT_MAX / INT_MIN */
#endif
