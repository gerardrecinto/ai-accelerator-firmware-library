// SPDX-License-Identifier: Apache-2.0
// EXERCISE 07. Run: modules/check.sh 07. Edit this file and impl.cpp.
#pragma once
#include <cstddef>
#include <cstdint>
#include <memory>

class Buffer {
public:
    explicit Buffer(std::size_t n);
    ~Buffer();
    Buffer(const Buffer &other);                 // JOB 1: shallow copy, double free. Delete it or deep copy.
    Buffer &operator=(const Buffer &other);
    // JOB 2: add Buffer(Buffer &&) noexcept and operator=(Buffer &&) noexcept
    std::uint8_t *data() const { return p_; }
    std::size_t size() const { return n_; }
private:
    std::uint8_t *p_;
    std::size_t n_;
};

// JOB 3: C code calls this. Without extern "C" the symbol is mangled and the link fails.
std::uint32_t buf_checksum(const std::uint8_t *p, std::size_t n);

// JOB 4: return std::unique_ptr<Buffer>, not a raw pointer the caller has to delete.
Buffer *make_buffer(std::size_t n);
