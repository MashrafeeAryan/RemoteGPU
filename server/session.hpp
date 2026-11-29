#pragma once

#include "driver.hpp"
#include "protocol/messages.hpp"

#include <map>

namespace relay {

struct Reply {
    CUresult result;
    Bytes data{};
};

class Session {
public:
    Session(const Driver& driver, CUdevice device) : driver_(driver), device_(device) {}
    Reply handle(Operation operation, ByteView payload);
    CUresult close();

private:
    struct Parameter {
        size_t offset;
        size_t size;
    };

    struct Function {
        CUfunction native;
        uint64_t module;
        std::vector<Parameter> parameters;
    };

    Reply device_request(Operation operation, Reader& request);
    Reply context_request(Operation operation, Reader& request);
    Reply memory_request(Operation operation, Reader& request);
    Reply kernel_request(Operation operation, Reader& request);
    Reply stream_request(Operation operation, Reader& request);
    Reply find_function(Reader& request);
    Reply launch_kernel(Reader& request);
    bool owns_range(CUdeviceptr pointer, size_t size) const;

    const Driver& driver_;
    CUdevice device_;
    CUcontext context_ = nullptr;
    uint64_t context_id_ = 0;
    uint64_t next_handle_ = 256;
    std::map<CUdeviceptr, size_t> allocations_;
    std::map<uint64_t, CUmodule> modules_;
    std::map<uint64_t, Function> functions_;
    std::map<uint64_t, CUstream> streams_;
};

inline Reply one_number(CUresult result, uint64_t number) {
    if (result != CUDA_SUCCESS) return {result};
    Writer reply;
    reply.u64(number);
    return {result, reply.take()};
}

} // namespace relay
