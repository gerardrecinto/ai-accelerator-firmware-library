// SPDX-License-Identifier: Apache-2.0
/* Register map of the SIMULATED accelerator ("ACCEL-SIM").
 * Invented for this lab. It does not describe any commercial device. */
#ifndef ACCEL_REGS_H
#define ACCEL_REGS_H
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ACCEL_CONTROL_ABI 1u
#define ACCEL_ID_VALUE 0xACC10001u
#define ACCEL_DEVMEM_SIZE 8192u

#define BIT(n) (1u << (n))
#define FIELD_GET(reg, shift, mask) (((reg) >> (shift)) & (mask))
#define FIELD_SET(reg, shift, mask, v) \
    (((reg) & ~((uint32_t)(mask) << (shift))) | (((uint32_t)(v) & (mask)) << (shift)))

/* CTRL */
#define CTRL_ENABLE BIT(0)
#define CTRL_RESET BIT(1)
#define CTRL_IRQ_EN BIT(2)
#define CTRL_START BIT(3) /* self clearing */

/* STATUS */
#define ST_READY BIT(0)
#define ST_BUSY BIT(1)
#define ST_DONE BIT(2)
#define ST_ERROR BIT(3)
#define ST_IN_RESET BIT(4)
#define ST_ERR_SHIFT 8u
#define ST_ERR_MASK 0xFFu

#define ST_ERR_CODE(st) FIELD_GET((st), ST_ERR_SHIFT, ST_ERR_MASK)

/* IRQ_STAT bits, cleared by writing the same bits to IRQ_CLR */
#define IRQ_DONE BIT(0)
#define IRQ_FAULT BIT(1)

/* FAULT_INJECT bits (simulation only) */
#define FI_HANG BIT(0)       /* engine never finishes, until reset */
#define FI_BAD_RESULT BIT(1) /* one-shot: flips a bit in the output */
#define FI_DMA_ERR BIT(2)    /* one-shot: device DMA error at completion */

enum accel_err {
    ERR_NONE = 0x00,
    ERR_BAD_INIT = 0x11,
    ERR_BAD_CMD = 0x12,
    ERR_DMA = 0x21,
    ERR_WDT = 0x31
};

enum accel_op { OP_NOP = 0, OP_RELU = 1, OP_DOT = 2, OP_MATVEC = 3, OP_MAX };

typedef struct {
    volatile uint32_t ctrl;         /* 0x00 */
    volatile uint32_t status;       /* 0x04 */
    volatile uint32_t cmd_op;       /* 0x08 */
    volatile uint32_t in_off;       /* 0x0C */
    volatile uint32_t in_len;       /* 0x10 */
    volatile uint32_t w_off;        /* 0x14 */
    volatile uint32_t out_off;      /* 0x18 */
    volatile uint32_t out_len;      /* 0x1C */
    volatile uint32_t irq_stat;     /* 0x20 */
    volatile uint32_t irq_clr;      /* 0x24 */
    volatile uint32_t wdt_load;     /* 0x28 reload value in ticks, 0 = off */
    volatile uint32_t wdt_kick;     /* 0x2C write 1 to reload */
    volatile uint32_t fault_inject; /* 0x30 */
    volatile uint32_t id;           /* 0x34 read only */
    volatile uint32_t cycles;       /* 0x38 */
} accel_regs_t;

#ifdef __cplusplus
}
#endif
#endif
