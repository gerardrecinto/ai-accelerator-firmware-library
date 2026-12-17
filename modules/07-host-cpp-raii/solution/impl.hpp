// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <cstddef>
#include <cstdint>
#include <memory>

class Buffer {
public:
    explicit Buffer(std::size_t n);
    ~Buffer();
    Buffer(const Buffer &) = delete;              // one owner: copying a raw owner is a bug
    Buffer &operator=(const Buffer &) = delete;
    Buffer(Buffer &&o) noexcept;
    Buffer &operator=(Buffer &&o) noexcept;
    std::uint8_t *data() const { return p_; }
    std::size_t size() const { return n_; }
private:
    std::uint8_t *p_;
    std::size_t n_;
};

extern "C" std::uint32_t buf_checksum(const std::uint8_t *p, std::size_t n);

std::unique_ptr<Buffer> make_buffer(std::size_t n);
