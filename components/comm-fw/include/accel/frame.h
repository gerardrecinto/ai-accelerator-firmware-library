// SPDX-License-Identifier: Apache-2.0
/* Serial frame: 0x7E | type | len | payload[len] | crc16(hi,lo)
 * CRC-16/CCITT-FALSE over type, len and payload. */
#ifndef ACCEL_FRAME_H
#define ACCEL_FRAME_H
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define FRAME_SOF 0x7Eu
#define FRAME_MAX_PAYLOAD 255u
#define FRAME_OVERHEAD 5u

uint16_t crc16_ccitt(const uint8_t *data, uint32_t len, uint16_t seed);
/* returns total bytes written, 0 if out is too small or len is too big */
uint32_t frame_encode(uint8_t type, const uint8_t *payload, uint8_t len,
                      uint8_t *out, uint32_t out_size);

typedef enum { FD_WAIT_SOF, FD_TYPE, FD_LEN, FD_PAYLOAD, FD_CRC_HI, FD_CRC_LO } fd_state_t;
typedef enum { FRAME_NONE = 0, FRAME_OK = 1, FRAME_BAD_CRC = -1 } frame_result_t;

typedef struct {
    fd_state_t state;
    uint8_t type;
    uint8_t len;
    uint8_t pos;
    uint8_t payload[FRAME_MAX_PAYLOAD];
    uint16_t crc_rx;
} frame_dec_t;

void frame_dec_init(frame_dec_t *d);
/* feed one byte; FRAME_OK means d->type, d->len, d->payload are valid */
frame_result_t frame_dec_feed(frame_dec_t *d, uint8_t byte);

#ifdef __cplusplus
}
#endif
#endif
