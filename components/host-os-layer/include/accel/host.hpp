// SPDX-License-Identifier: Apache-2.0
// Host-side device management in C++17.
// Wraps the C driver (extern "C") with RAII, move-only handles and a
// worker thread that owns the device.
#ifndef ACCEL_HOST_HPP
#define ACCEL_HOST_HPP

#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <thread>
#include <vector>

extern "C" {
#include "accel/driver.h"
}

namespace accel_host {

#define ACCEL_HOST_ABI 1u

class AccelError : public std::runtime_error {
public:
    AccelError(const char *what, accel_status_t s)
        : std::runtime_error(std::string(what) + ": " + accel_strerror(s)), status_(s) {}
    accel_status_t status() const noexcept { return status_; }

private:
    accel_status_t status_;
};

struct DevCloser {
    void operator()(accel_dev_t *d) const noexcept { accel_dev_close(d); }
};

// Move-only owner of one accel_dev_t. Never copied, always closed once.
class Device {
public:
    static Device open(bool use_irq = false);

    Device(Device &&) noexcept = default;
    Device &operator=(Device &&) noexcept = default;
    Device(const Device &) = delete;
    Device &operator=(const Device &) = delete;

    std::vector<int8_t> relu(const std::vector<int8_t> &in);
    int32_t dot(const std::vector<int8_t> &a, const std::vector<int8_t> &b);
    std::vector<int32_t> matvec(const std::vector<int8_t> &w, const std::vector<int8_t> &x,
                                uint32_t rows);
    void recover();
    void inject_fault(uint32_t fi_mask) { accel_inject_fault(dev_.get(), fi_mask); }
    accel_dev_t *raw() noexcept { return dev_.get(); }

private:
    explicit Device(accel_dev_t *d) : dev_(d) {}
    std::unique_ptr<accel_dev_t, DevCloser> dev_;
};

struct Request {
    enum class Kind { Relu, Dot, Matvec } kind = Kind::Relu;
    uint64_t id = 0;
    std::vector<int8_t> a; // input (relu), first half (dot), x (matvec)
    std::vector<int8_t> b; // second half (dot), weights (matvec)
    uint32_t rows = 0;
    uint32_t inject = 0; // FI_* mask applied right before the job
};

struct Result {
    uint64_t id = 0;
    accel_status_t status = ACCEL_OK;
    std::vector<int32_t> values;
};

// Thread-safe list of finished results. Every access takes the mutex.
class CompletionBoard {
public:
    void post(Result r);
    std::vector<Result> drain();
    size_t size() const;
    bool wait_for_count(size_t n, std::chrono::milliseconds timeout) const;

private:
    mutable std::mutex mu_;
    mutable std::condition_variable cv_;
    std::vector<Result> items_;
};

// Owns a Device on a worker thread. Callers submit requests from any
// thread and read results from the board.
class DeviceManager {
public:
    explicit DeviceManager(bool use_irq = false);
    ~DeviceManager();
    DeviceManager(const DeviceManager &) = delete;
    DeviceManager &operator=(const DeviceManager &) = delete;

    uint64_t submit(Request r);
    bool wait_for(size_t n, std::chrono::milliseconds timeout) const;
    std::vector<Result> results() { return board_->drain(); }
    std::shared_ptr<CompletionBoard> board() const { return board_; }

private:
    void worker();

    std::shared_ptr<CompletionBoard> board_;
    Device dev_;
    std::mutex mu_;
    std::condition_variable cv_;
    std::deque<Request> queue_;
    bool stop_ = false;
    uint64_t next_id_ = 1;
    std::thread thread_;
};

} // namespace accel_host
#endif
