// SPDX-License-Identifier: Apache-2.0
#include <gtest/gtest.h>
#include <atomic>
#include <thread>
#include "accel/host.hpp"
extern "C" {
#include "accel/model.h"
}

using namespace accel_host;

TEST(Device, ReluMatchesReference)
{
    Device d = Device::open();
    std::vector<int8_t> in{-5, 3, 0, 7, -1, 100, -128, 127};
    std::vector<int8_t> ref(in.size());
    accel_ref_relu(in.data(), in.size(), ref.data());
    EXPECT_EQ(d.relu(in), ref);
}

TEST(Device, DotAndMatvec)
{
    Device d = Device::open(true);
    std::vector<int8_t> a{1, 2, 3, 4}, b{4, 3, 2, 1};
    EXPECT_EQ(d.dot(a, b), 20);
    std::vector<int8_t> w{1, 0, 0, 0, 1, 0}, x{9, 8, 7};
    EXPECT_EQ(d.matvec(w, x, 2), (std::vector<int32_t>{9, 8}));
}

TEST(Device, MoveTransfersOwnership)
{
    Device a = Device::open();
    accel_dev_t *raw = a.raw();
    Device b = std::move(a);
    EXPECT_EQ(b.raw(), raw);
    EXPECT_EQ(a.raw(), nullptr); // moved-from owner is empty, no double close
    Device c = Device::open();
    c = std::move(b);
    EXPECT_EQ(c.raw(), raw);
}

TEST(Device, ErrorsBecomeExceptionsWithStatus)
{
    Device d = Device::open();
    try {
        d.dot({1, 2, 3}, {1, 2});
        FAIL() << "expected AccelError";
    } catch (const AccelError &e) {
        EXPECT_EQ(e.status(), ACCEL_E_INVAL);
    }
    d.inject_fault(FI_DMA_ERR);
    try {
        d.relu({1, 2, 3});
        FAIL() << "expected AccelError";
    } catch (const AccelError &e) {
        EXPECT_EQ(e.status(), ACCEL_E_DMA);
    }
    EXPECT_EQ(d.relu({-1, 2}), (std::vector<int8_t>{0, 2}));
}

TEST(CompletionBoard, ManyProducersLoseNothing)
{
    CompletionBoard board;
    const int threads = 4, per = 500;
    std::vector<std::thread> ts;
    for (int t = 0; t < threads; t++)
        ts.emplace_back([&board, t] {
            for (int i = 0; i < per; i++) {
                Result r;
                r.id = static_cast<uint64_t>(t * per + i);
                board.post(std::move(r));
            }
        });
    for (auto &t : ts)
        t.join();
    EXPECT_EQ(board.size(), static_cast<size_t>(threads * per));
}

TEST(CompletionBoard, ReaderDrainsWhileWritersPost)
{
    CompletionBoard board;
    std::atomic<bool> done{false};
    size_t seen = 0;
    std::thread reader([&] {
        while (!done.load() || board.size())
            seen += board.drain().size();
    });
    std::thread w1([&] { for (int i = 0; i < 1000; i++) board.post(Result{}); });
    std::thread w2([&] { for (int i = 0; i < 1000; i++) board.post(Result{}); });
    w1.join();
    w2.join();
    done = true;
    reader.join();
    seen += board.drain().size();
    EXPECT_EQ(seen, 2000u);
}

TEST(DeviceManager, RunsManyJobsInOrderOfSubmission)
{
    DeviceManager mgr;
    for (int i = 0; i < 30; i++) {
        Request r;
        r.kind = Request::Kind::Dot;
        r.a = {1, 2, 3, static_cast<int8_t>(i)};
        r.b = {1, 1, 1, 1};
        mgr.submit(r);
    }
    ASSERT_TRUE(mgr.wait_for(30, std::chrono::seconds(10)));
    auto res = mgr.results();
    ASSERT_EQ(res.size(), 30u);
    for (size_t i = 0; i < res.size(); i++) {
        EXPECT_EQ(res[i].status, ACCEL_OK);
        EXPECT_EQ(res[i].values.at(0), 6 + static_cast<int>(i));
    }
}

TEST(DeviceManager, FaultInTheMiddleOnlyHurtsThatJob)
{
    DeviceManager mgr;
    for (int i = 0; i < 6; i++) {
        Request r;
        r.kind = Request::Kind::Relu;
        r.a = {-1, 2, -3, 4};
        if (i == 3)
            r.inject = FI_HANG;
        mgr.submit(r);
    }
    ASSERT_TRUE(mgr.wait_for(6, std::chrono::seconds(10)));
    auto res = mgr.results();
    int bad = 0;
    for (auto &r : res)
        bad += r.status != ACCEL_OK;
    EXPECT_EQ(bad, 1);
    EXPECT_EQ(res[3].status, ACCEL_E_TIMEOUT);
}

TEST(DeviceManager, DestructorJoinsWithJobsQueued)
{
    auto board = std::shared_ptr<CompletionBoard>();
    {
        DeviceManager mgr;
        board = mgr.board(); // shared_ptr keeps the board alive after the manager is gone
        for (int i = 0; i < 20; i++) {
            Request r;
            r.a = {1, 2, 3};
            mgr.submit(r);
        }
    }
    EXPECT_EQ(board->size(), 20u);
}
