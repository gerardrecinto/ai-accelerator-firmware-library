// SPDX-License-Identifier: Apache-2.0
#include <cstdio>
#include <cstring>
#include <type_traits>
#include <utility>
#include "impl.hpp"
extern "C" std::uint32_t c_side_checksum(void);
static int fails;
#define CHECK(c) do { if (!(c)) { std::printf("FAIL line %d: %s\n", __LINE__, #c); fails++; } } while (0)

int main()
{
    CHECK(!std::is_copy_constructible<Buffer>::value);               // JOB 1: one owner, no copies
    CHECK(std::is_nothrow_move_constructible<Buffer>::value);     // JOB 2
    CHECK(std::is_nothrow_move_assignable<Buffer>::value);
    Buffer a(16);
    std::memset(a.data(), 7, 16);
    Buffer b(std::move(a));
    CHECK(a.data() == nullptr && a.size() == 0);                  // moved-from is empty, not dangling
    CHECK(b.size() == 16 && b.data()[0] == 7);
    Buffer c(4);
    c = std::move(b);
    CHECK(c.size() == 16 && b.data() == nullptr);
    CHECK(c_side_checksum() == ((((1u * 31 + 2) * 31 + 3) * 31) + 4));  // JOB 3 (a link error until fixed)
    auto up = make_buffer(8);                                     // JOB 4
    CHECK(static_cast<bool>(up) && up->size() == 8);
    if (!fails) std::printf("all checks passed\n");
    return fails ? 1 : 0;
}
