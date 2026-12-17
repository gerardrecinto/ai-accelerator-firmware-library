// SPDX-License-Identifier: Apache-2.0
#include "impl.hpp"
#include <cstring>

Buffer::Buffer(std::size_t n) : p_(new std::uint8_t[n]()), n_(n) {}
Buffer::~Buffer() { delete[] p_; }
Buffer::Buffer(const Buffer &o) : p_(o.p_), n_(o.n_) {}
Buffer &Buffer::operator=(const Buffer &o) { p_ = o.p_; n_ = o.n_; return *this; }

std::uint32_t buf_checksum(const std::uint8_t *p, std::size_t n)
{
    std::uint32_t s = 0;
    for (std::size_t i = 0; i < n; i++)
        s = s * 31u + p[i];
    return s;
}

Buffer *make_buffer(std::size_t n) { return new Buffer(n); }
