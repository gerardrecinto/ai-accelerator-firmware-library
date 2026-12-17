// SPDX-License-Identifier: Apache-2.0
/* Control firmware: the code that would run on the device's embedded
 * controller. Boots, pulls commands from the command queue, programs the
 * engine registers, handles completion by IRQ or polling, kicks the
 * watchdog and reports faults. */
#ifndef ACCEL_CTRLFW_H
#define ACCEL_CTRLFW_H
#include "accel/model.h"
#include "accel/queues.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum { FW_BOOT = 0, FW_IDLE, FW_RUNNING, FW_FAULT } fw_state_t;

typedef struct {
    uint32_t completed;
    uint32_t timeouts;
    uint32_t faults;
    uint32_t wdt_resets;
    uint32_t boots;
} ctrlfw_stats_t;

typedef struct {
    accel_model_t *hw;
    accel_queue_t *cmdq;
    accel_queue_t *cq;
    fw_state_t state;
    volatile uint32_t irq_flag; /* written by the ISR, read by the main loop */
    uint32_t now;
    uint32_t deadline;
    uint32_t started_at;
    accel_cmd_t cur;
    int use_irq;
    int stall; /* test hook: stop kicking the watchdog */
    ctrlfw_stats_t stats;
} ctrlfw_t;

#define CTRLFW_WDT_TICKS 200u

typedef enum {
    BOOT_OK = 0,
    BOOT_ERR_ID = -1,
    BOOT_ERR_MEM = -2
} boot_result_t;

/* stages: memory test, ID check, watchdog arm, queue reset */
boot_result_t ctrlfw_boot(ctrlfw_t *fw, accel_model_t *hw, accel_queue_t *cmdq,
                          accel_queue_t *cq, int use_irq);
void ctrlfw_tick(ctrlfw_t *fw);
void ctrlfw_poll(ctrlfw_t *fw);
void ctrlfw_isr(ctrlfw_t *fw);
const char *ctrlfw_state_name(fw_state_t s);

#ifdef __cplusplus
}
#endif
#endif
