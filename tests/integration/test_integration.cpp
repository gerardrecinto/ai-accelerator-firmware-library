// SPDX-License-Identifier: Apache-2.0
// Cross-component tests: all four components together, through the C++ layer.
#include <gtest/gtest.h>
#include "accel/host.hpp"
extern "C" {
#include "accel/model.h"
}

using namespace accel_host;

TEST(Integration, AbiVersionsAgree)
{
    EXPECT_EQ(ACCEL_COMM_ABI, 1u);
    EXPECT_EQ(ACCEL_CONTROL_ABI, 1u);
    EXPECT_EQ(accel_driver_abi(), 1u);
    EXPECT_EQ(ACCEL_HOST_ABI, 1u);
}

TEST(Integration, EveryErrorCodeReachesTheCaller)
{
    Device d = Device::open();
    d.inject_fault(FI_DMA_ERR);
    try {
        d.relu({1, 2});
        FAIL();
    } catch (const AccelError &e) {
        EXPECT_EQ(e.status(), ACCEL_E_DMA);
    }
    d.inject_fault(FI_HANG);
    try {
        d.relu({1, 2});
        FAIL();
    } catch (const AccelError &e) {
        EXPECT_EQ(e.status(), ACCEL_E_TIMEOUT);
    }
    EXPECT_EQ(d.relu({-4, 4}), (std::vector<int8_t>{0, 4}));
}

TEST(Integration, ThreadedManagerMatchesGoldenMatvec)
{
    DeviceManager mgr(true);
    std::vector<int8_t> w(8 * 16), x(16);
    for (size_t i = 0; i < w.size(); i++) w[i] = static_cast<int8_t>(i % 13 - 6);
    for (size_t i = 0; i < x.size(); i++) x[i] = static_cast<int8_t>(i * 5 % 17 - 8);
    std::vector<int32_t> ref(8);
    accel_ref_matvec(w.data(), x.data(), 8, 16, ref.data());
    for (int i = 0; i < 25; i++) {
        Request r;
        r.kind = Request::Kind::Matvec;
        r.a = x;
        r.b = w;
        r.rows = 8;
        mgr.submit(r);
    }
    ASSERT_TRUE(mgr.wait_for(25, std::chrono::seconds(10)));
    for (auto &r : mgr.results()) {
        EXPECT_EQ(r.status, ACCEL_OK);
        EXPECT_EQ(r.values, ref);
    }
}
