// SPDX-License-Identifier: Apache-2.0
/* Device driver interface (host side). Stable C ABI. */
#ifndef ACCEL_DRIVER_H
#define ACCEL_DRIVER_H
#include <stdint.h>
#include "accel/regs.h"
#include "accel/ctrlfw.h"

#ifdef __cplusplus
extern "C" {
#endif

#define ACCEL_DRIVER_ABI 1u

typedef enum {
    ACCEL_OK = 0,
    ACCEL_E_INVAL = -1,
    ACCEL_E_TIMEOUT = -2,
    ACCEL_E_HW = -3,
    ACCEL_E_DMA = -4,
    ACCEL_E_BUSY = -5,
    ACCEL_E_NOMEM = -6,
    ACCEL_E_INIT = -7
} accel_status_t;

typedef struct accel_dev accel_dev_t;

typedef struct {
    int use_irq;           /* 1: complete on IRQ, 0: poll STATUS */
    uint32_t timeout_ticks; /* per job, 0 = default */
    accel_regs_t *regs;    /* NULL: driver allocates a register block on the heap */
} accel_cfg_t;

typedef struct {
    uint32_t op;
    const void *in;
    uint32_t in_len;
    const void *weights;
    uint32_t w_len;
    void *out;
    uint32_t out_len; /* in: capacity, out: bytes produced */
} accel_job_t;

uint32_t accel_driver_abi(void);
/* creates the device (heap), runs firmware boot and the hardware bring-up sequence */
accel_status_t accel_dev_open(accel_dev_t **out, const accel_cfg_t *cfg);
void accel_dev_close(accel_dev_t *dev);
accel_status_t accel_run(accel_dev_t *dev, accel_job_t *job);
/* reset the engine and redo bring-up after a timeout or fault */
accel_status_t accel_dev_recover(accel_dev_t *dev);
void accel_inject_fault(accel_dev_t *dev, uint32_t fi_mask);
/* test hooks */
void accel_debug_stall_firmware(accel_dev_t *dev, int stall);
void accel_debug_step(accel_dev_t *dev, uint32_t n);
void accel_debug_dma_bus_error(accel_dev_t *dev);
uint32_t accel_last_err_code(const accel_dev_t *dev);
const ctrlfw_stats_t *accel_fw_stats(const accel_dev_t *dev);
fw_state_t accel_fw_state(const accel_dev_t *dev);
const char *accel_strerror(accel_status_t s);

#ifdef __cplusplus
}
#endif
#endif
