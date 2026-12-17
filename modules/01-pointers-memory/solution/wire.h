// SPDX-License-Identifier: Apache-2.0
#ifndef WIRE_H
#define WIRE_H
#include <stdint.h>
typedef struct __attribute__((packed)) {
    uint8_t op;
    uint32_t addr;
    uint16_t len;
} wire_hdr_t;
#endif
