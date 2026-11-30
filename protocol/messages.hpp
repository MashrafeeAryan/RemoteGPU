#pragma once

#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <utility>
#include <vector>

namespace relay {

enum class Operation : uint32_t {
    hello = 0,
    driver_version,
    device_name,
    device_attribute,
    device_memory,
    create_context,
    destroy_context,
    check_context,
    synchronize_context,
    allocate_memory,
    free_memory,
    memory_info,
    upload_memory,
    download_memory,
    copy_memory,
    fill_bytes,
    fill_words,
    load_module,
    unload_module,
    find_function,
    launch_kernel,
    create_stream,
    synchronize_stream,
    destroy_stream,
    check_memory_range
};

using Bytes = std::vector<uint8_t>;
using ByteView = std::span<const uint8_t>;
constexpr uint32_t protocol_magic = 0x4b524c59; // Stable wire marker
constexpr uint32_t protocol_version = 1;
constexpr size_t max_payload = 16 * 1024 * 1024;
constexpr size_t copy_chunk = 8 * 1024 * 1024;
constexpr size_t max_module_size = max_payload - sizeof(uint64_t);
constexpr size_t max_name_size = 1024;
constexpr size_t max_kernel_params = 1024;
constexpr size_t max_kernel_param_bytes = 32 * 1024;

class ProtocolError : public std::runtime_error {
public:
    using std::runtime_error::runtime_error;
};

class Writer {
public:
    void u32(uint32_t value) { number(value, 4); }
    void u64(uint64_t value) { number(value, 8); }
    void bytes(ByteView value) {
        if (!value.empty()) data_.insert(data_.end(), value.begin(), value.end());
    }
    const Bytes& data() const { return data_; }
    Bytes take() { return std::move(data_); }

private:
    void number(uint64_t value, int width) {
        for (int i = width - 1; i >= 0; --i) {
            data_.push_back(static_cast<uint8_t>(value >> (i * 8)));
        }
    }
    Bytes data_;
};

class Reader {
public:
    explicit Reader(ByteView data) : remaining_(data) {}
    uint32_t u32() { return static_cast<uint32_t>(number(4)); }
    uint64_t u64() { return number(8); }
    ByteView bytes(size_t length) {
        if (length > remaining_.size()) throw ProtocolError("truncated message");
        auto result = remaining_.first(length);
        remaining_ = remaining_.subspan(length);
        return result;
    }
    size_t remaining() const { return remaining_.size(); }
    void finish() const {
        if (!remaining_.empty()) throw ProtocolError("extra bytes in message");
    }

private:
    uint64_t number(size_t width) {
        uint64_t result = 0;
        for (auto byte : bytes(width)) result = (result << 8) | byte;
        return result;
    }
    ByteView remaining_;
};

struct Frame {
    Operation operation;
    uint32_t status;
    Bytes payload;
};

inline ByteView bytes_at(const void* address, size_t size) {
    return {static_cast<const uint8_t*>(address), size};
}

} // namespace relay
