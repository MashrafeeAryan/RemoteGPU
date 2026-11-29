#include "session.hpp"

#include <iterator>
#include <limits>

namespace relay {

bool Session::owns_range(CUdeviceptr pointer, size_t size) const {
    if (size == 0) return true;
    const auto after = allocations_.upper_bound(pointer);
    if (after == allocations_.begin()) return false;
    const auto [base, capacity] = *std::prev(after);
    const auto offset = pointer - base;
    return offset <= capacity && size <= capacity - offset;
}

Reply Session::memory_request(Operation operation, Reader& request) {
    if (operation == Operation::memory_info) {
        request.finish();
        size_t free = 0;
        size_t total = 0;
        const auto result = driver_.memory_info(&free, &total);
        if (result != CUDA_SUCCESS) return {result};
        Writer reply;
        reply.u64(free);
        reply.u64(total);
        return {result, reply.take()};
    }

    const auto first = request.u64();
    if (operation == Operation::allocate_memory) {
        request.finish();
        CUdeviceptr address = 0;
        const auto result = driver_.allocate_memory(&address, first);
        if (result == CUDA_SUCCESS) allocations_.emplace(address, first);
        return one_number(result, address);
    }
    if (operation == Operation::free_memory) {
        request.finish();
        if (!allocations_.contains(first)) return {CUDA_ERROR_INVALID_VALUE};
        const auto result = driver_.free_memory(first);
        if (result == CUDA_SUCCESS) allocations_.erase(first);
        return {result};
    }

    const auto size = request.u64();
    switch (operation) {
        case Operation::check_memory_range:
            request.finish();
            return {owns_range(first, size) ? CUDA_SUCCESS : CUDA_ERROR_INVALID_VALUE};
        case Operation::upload_memory: {
            if (size > copy_chunk) return {CUDA_ERROR_INVALID_VALUE};
            const auto data = request.bytes(size);
            request.finish();
            if (!owns_range(first, size)) return {CUDA_ERROR_INVALID_VALUE};
            return {driver_.upload_memory(first, data.data(), size)};
        }
        case Operation::download_memory: {
            request.finish();
            if (size > copy_chunk || !owns_range(first, size)) return {CUDA_ERROR_INVALID_VALUE};
            Bytes data(size);
            const auto result = driver_.download_memory(data.data(), first, size);
            if (result != CUDA_SUCCESS) return {result};
            return {result, std::move(data)};
        }
        case Operation::copy_memory: {
            const auto source = request.u64();
            request.finish();
            if (!owns_range(first, size) || !owns_range(source, size)) {
                return {CUDA_ERROR_INVALID_VALUE};
            }
            return {driver_.copy_memory(first, source, size)};
        }
        case Operation::fill_bytes: {
            const auto value = request.u32();
            request.finish();
            if (value > 255 || !owns_range(first, size)) return {CUDA_ERROR_INVALID_VALUE};
            return {driver_.fill_bytes(first, static_cast<unsigned char>(value), size)};
        }
        case Operation::fill_words: {
            const auto value = request.u32();
            request.finish();
            if (size > std::numeric_limits<size_t>::max() / 4 || !owns_range(first, size * 4)) {
                return {CUDA_ERROR_INVALID_VALUE};
            }
            return {driver_.fill_words(first, value, size)};
        }
        default:
            return {CUDA_ERROR_NOT_SUPPORTED};
    }
}

} // namespace relay
