#pragma once

#include "kernelrelay/cuda.h"
#include "protocol/socket.hpp"

#include <cstdio>
#include <map>
#include <mutex>

namespace relay {

struct Parameter {
    size_t offset;
    size_t size;
};

struct Function {
    uint64_t module;
    std::vector<Parameter> parameters;
};

class Client {
public:
    CUresult initialize();
    CUresult session_status() const;
    Frame request(Operation operation, const Writer& data = {});
    void disconnect() { socket_ = Socket(); }
    std::mutex mutex;
    std::map<uint64_t, Function> functions;

private:
    Socket socket_;
    bool connected_before_ = false;
};

extern thread_local uint64_t current_context;
Client& client();

template <typename Action>
CUresult api(Action action) noexcept {
    auto& connection = client();
    std::lock_guard lock(connection.mutex);
    try {
        return action(connection);
    } catch (const std::bad_alloc&) {
        connection.disconnect();
        return CUDA_ERROR_OUT_OF_MEMORY;
    } catch (const std::exception& error) {
        std::fprintf(stderr, "KernelRelay: %s\n", error.what());
        connection.disconnect();
        return CUDA_ERROR_OPERATING_SYSTEM;
    }
}

template <typename Handle>
uint64_t handle_id(Handle handle) {
    return reinterpret_cast<uintptr_t>(handle);
}

template <typename Handle>
Handle handle_from_id(uint64_t id) {
    return reinterpret_cast<Handle>(static_cast<uintptr_t>(id));
}

inline CUresult status(const Frame& frame) {
    return static_cast<CUresult>(frame.status);
}

inline Writer context_request() {
    Writer request;
    request.u64(current_context);
    return request;
}

template <typename Number>
CUresult read_number(const Frame& reply, Number& output) {
    if (status(reply) == CUDA_SUCCESS) {
        Reader data(reply.payload);
        const auto value = data.u64();
        data.finish();
        output = static_cast<Number>(value);
    }
    return status(reply);
}

} // namespace relay
