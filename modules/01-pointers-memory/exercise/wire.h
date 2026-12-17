// SPDX-License-Identifier: Apache-2.0
// JOB 4: the compiler pads this struct. It must be exactly 7 bytes. Hint: attribute packed.
#ifndef WIRE_H
#define WIRE_H
#include <stdint.h>
typedef struct {
    uint8_t op;
    uint32_t addr;
    uint16_t len;
} wire_hdr_t;
#endif
