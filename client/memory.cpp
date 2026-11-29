#include "client.hpp"

#include <algorithm>
#include <cstring>
#include <limits>

using namespace relay;

namespace {

CUresult check_large_copy(Client& connection, CUdeviceptr address, size_t bytes) {
    if (bytes <= copy_chunk) return CUDA_SUCCESS;
    auto request = context_request();
    request.u64(address);
    request.u64(bytes);
    return status(connection.request(Operation::check_memory_range, request));
}

} // namespace

CUresult cuMemAlloc_v2(CUdeviceptr* pointer, size_t bytes) {
    if (!pointer) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        auto request = context_request();
        request.u64(bytes);
        return read_number(connection.request(Operation::allocate_memory, request), *pointer);
    });
}

CUresult cuMemFree_v2(CUdeviceptr pointer) {
    return api([&](Client& connection) {
        auto request = context_request();
        request.u64(pointer);
        return status(connection.request(Operation::free_memory, request));
    });
}

CUresult cuMemGetInfo_v2(size_t* free_bytes, size_t* total_bytes) {
    if (!free_bytes || !total_bytes) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        const auto reply = connection.request(Operation::memory_info, context_request());
        if (status(reply) != CUDA_SUCCESS) return status(reply);
        Reader data(reply.payload);
        const auto free = data.u64();
        const auto total = data.u64();
        data.finish();
        *free_bytes = free;
        *total_bytes = total;
        return CUDA_SUCCESS;
    });
}

CUresult cuMemcpyHtoD_v2(CUdeviceptr destination, const void* source, size_t bytes) {
    if ((!source && bytes != 0) || bytes > std::numeric_limits<CUdeviceptr>::max() - destination) {
        return CUDA_ERROR_INVALID_VALUE;
    }
    return api([&](Client& connection) {
        const auto valid = check_large_copy(connection, destination, bytes);
        if (valid != CUDA_SUCCESS) return valid;
        size_t offset = 0;
        do {
            const auto count = std::min(bytes - offset, copy_chunk);
            auto request = context_request();
            request.u64(destination + offset);
            request.u64(count);
            if (count != 0) request.bytes(bytes_at(static_cast<const uint8_t*>(source) + offset, count));
            const auto result = status(connection.request(Operation::upload_memory, request));
            if (result != CUDA_SUCCESS) return result;
            offset += count;
        } while (offset < bytes);
        return CUDA_SUCCESS;
    });
}

CUresult cuMemcpyDtoH_v2(void* destination, CUdeviceptr source, size_t bytes) {
    if ((!destination && bytes != 0) || bytes > std::numeric_limits<CUdeviceptr>::max() - source) {
        return CUDA_ERROR_INVALID_VALUE;
    }
    return api([&](Client& connection) {
        const auto valid = check_large_copy(connection, source, bytes);
        if (valid != CUDA_SUCCESS) return valid;
        size_t offset = 0;
        do {
            const auto count = std::min(bytes - offset, copy_chunk);
            auto request = context_request();
            request.u64(source + offset);
            request.u64(count);
            const auto reply = connection.request(Operation::download_memory, request);
            if (status(reply) != CUDA_SUCCESS) return status(reply);
            if (reply.payload.size() != count) throw ProtocolError("incorrect memory copy response");
            if (count != 0) {
                std::memcpy(static_cast<uint8_t*>(destination) + offset, reply.payload.data(), count);
            }
            offset += count;
        } while (offset < bytes);
        return CUDA_SUCCESS;
    });
}

CUresult cuMemcpyDtoD_v2(CUdeviceptr destination, CUdeviceptr source, size_t bytes) {
    return api([&](Client& connection) {
        auto request = context_request();
        request.u64(destination);
        request.u64(bytes);
        request.u64(source);
        return status(connection.request(Operation::copy_memory, request));
    });
}

namespace {

CUresult fill(Operation operation, CUdeviceptr destination, unsigned int value, size_t count) {
    return api([&](Client& connection) {
        auto request = context_request();
        request.u64(destination);
        request.u64(count);
        request.u32(value);
        return status(connection.request(operation, request));
    });
}

} // namespace

CUresult cuMemsetD8_v2(CUdeviceptr destination, unsigned char value, size_t count) {
    return fill(Operation::fill_bytes, destination, value, count);
}

CUresult cuMemsetD32_v2(CUdeviceptr destination, unsigned int value, size_t count) {
    return fill(Operation::fill_words, destination, value, count);
}
