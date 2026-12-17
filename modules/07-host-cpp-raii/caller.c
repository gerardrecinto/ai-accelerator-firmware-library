// SPDX-License-Identifier: Apache-2.0
// Plain C calling into the C++ library. Compiled with gcc, not g++.
#include <stddef.h>
#include <stdint.h>
uint32_t buf_checksum(const uint8_t *p, size_t n);
uint32_t c_side_checksum(void)
{
    const uint8_t data[4] = { 1, 2, 3, 4 };
    return buf_checksum(data, 4);
}
