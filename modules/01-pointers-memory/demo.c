// SPDX-License-Identifier: Apache-2.0
// Module 01 demo: pointers, structs, unions, enums, function pointers, stack vs heap, static/const/volatile.
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef enum { CMD_RESET = 1, CMD_RUN = 2, CMD_HALT = 3 } cmd_t;

typedef struct {
    uint8_t op;     /* offset 0 */
    uint32_t addr;  /* offset 4: 3 bytes of padding before it */
    uint16_t len;   /* offset 8 */
} packet_t;

typedef union {
    float f;
    uint32_t bits;
} float_bits_t;

typedef int (*handler_t)(int);
static int on_reset(int x) { return x * 0; }
static int on_run(int x) { return x + 1; }

static int counter(void)
{
    static int calls; /* lives in .bss, keeps its value between calls */
    return ++calls;
}

int main(void)
{
    int stack_var = 42;                      /* stack: gone when main returns */
    int *heap_var = malloc(sizeof *heap_var); /* heap: lives until free() */
    *heap_var = 7;
    int *p = &stack_var;
    printf("*p=%d *heap=%d sizeof(packet_t)=%zu\n", *p, *heap_var, sizeof(packet_t));
    printf("offsets: op=%zu addr=%zu len=%zu\n", offsetof(packet_t, op), offsetof(packet_t, addr),
           offsetof(packet_t, len));

    float_bits_t u = { .f = 1.0f };
    printf("1.0f as bits: 0x%08x\n", u.bits);

    handler_t table[] = { NULL, on_reset, on_run };
    printf("table[CMD_RUN](41)=%d\n", table[CMD_RUN](41));

    counter(); counter();
    printf("counter()=%d\n", counter());

    const int limit = 10;                 /* const: the compiler rejects writes */
    volatile uint32_t reg = 0;            /* volatile: every access really happens */
    reg = limit; reg = reg + 1;
    printf("reg=%u\n", (unsigned)reg);
    free(heap_var);
    return 0;
}
