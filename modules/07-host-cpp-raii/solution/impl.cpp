// SPDX-License-Identifier: Apache-2.0
#include "impl.hpp"
#include <utility>

Buffer::Buffer(std::size_t n) : p_(new std::uint8_t[n]()), n_(n) {}
Buffer::~Buffer() { delete[] p_; }  // deleting nullptr is fine, so a moved-from Buffer is safe

Buffer::Buffer(Buffer &&o) noexcept : p_(o.p_), n_(o.n_)
{
    o.p_ = nullptr;
    o.n_ = 0;
}

Buffer &Buffer::operator=(Buffer &&o) noexcept
{
    if (this != &o) {
        delete[] p_;
        p_ = o.p_;
        n_ = o.n_;
        o.p_ = nullptr;
        o.n_ = 0;
    }
    return *this;
}

extern "C" std::uint32_t buf_checksum(const std::uint8_t *p, std::size_t n)
{
    std::uint32_t s = 0;
    for (std::size_t i = 0; i < n; i++)
        s = s * 31u + p[i];
    return s;
}

std::unique_ptr<Buffer> make_buffer(std::size_t n) { return std::make_unique<Buffer>(n); }
