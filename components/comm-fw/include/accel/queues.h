// SPDX-License-Identifier: Apache-2.0
/* Typed command and completion queues built on the byte ring. */
#ifndef ACCEL_QUEUES_H
#define ACCEL_QUEUES_H
#include "accel/ringbuf.h"

#ifdef __cplusplus
extern "C" {
#endif

#define ACCEL_COMM_ABI 1u

typedef struct {
    uint32_t tag;
    uint32_t op;
    uint32_t in_off;
    uint32_t in_len;
    uint32_t w_off;
    uint32_t out_off;
    uint32_t out_len;
    uint32_t timeout_ticks;
} accel_cmd_t;

typedef struct {
    uint32_t tag;
    int32_t status;   /* 0 ok, negative = failure class, see accel_cmpl_status */
    uint32_t err_code; /* copy of STATUS.ERR_CODE when status != 0 */
    uint32_t out_len;
    uint32_t ticks;
} accel_cmpl_t;

enum accel_cmpl_status {
    CMPL_OK = 0,
    CMPL_HW_ERROR = -1,
    CMPL_TIMEOUT = -2,
    CMPL_NOT_READY = -3
};

typedef struct {
    rb_t rb;
    uint32_t dropped;
} accel_queue_t;

int accel_cmdq_init(accel_queue_t *q, uint8_t *storage, uint32_t size);
int accel_cmdq_push(accel_queue_t *q, const accel_cmd_t *c);
int accel_cmdq_pop(accel_queue_t *q, accel_cmd_t *c);
int accel_cmplq_push(accel_queue_t *q, const accel_cmpl_t *c);
int accel_cmplq_pop(accel_queue_t *q, accel_cmpl_t *c);

#ifdef __cplusplus
}
#endif
#endif
