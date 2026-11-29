#include "session.hpp"

#include <cstring>

namespace relay {

Reply Session::handle(Operation operation, ByteView payload) {
    Reader request(payload);
    switch (operation) {
        case Operation::driver_version:
        case Operation::device_name:
        case Operation::device_attribute:
        case Operation::device_memory:
            return device_request(operation, request);
        case Operation::create_context:
        case Operation::destroy_context:
        case Operation::check_context:
        case Operation::synchronize_context:
            return context_request(operation, request);
        default:
            break;
    }

    if (request.u64() != context_id_ || !context_) return {CUDA_ERROR_INVALID_CONTEXT};
    switch (operation) {
        case Operation::allocate_memory:
        case Operation::free_memory:
        case Operation::memory_info:
        case Operation::upload_memory:
        case Operation::download_memory:
        case Operation::copy_memory:
        case Operation::fill_bytes:
        case Operation::fill_words:
        case Operation::check_memory_range:
            return memory_request(operation, request);
        case Operation::load_module:
        case Operation::unload_module:
        case Operation::find_function:
        case Operation::launch_kernel:
            return kernel_request(operation, request);
        case Operation::create_stream:
        case Operation::synchronize_stream:
        case Operation::destroy_stream:
            return stream_request(operation, request);
        default:
            return {CUDA_ERROR_NOT_SUPPORTED};
    }
}

Reply Session::device_request(Operation operation, Reader& request) {
    switch (operation) {
        case Operation::driver_version: {
            request.finish();
            int version = 0;
            const auto result = driver_.version(&version);
            return one_number(result, version);
        }
        case Operation::device_name: {
            request.finish();
            char name[256]{};
            const auto result = driver_.device_name(name, sizeof(name), device_);
            if (result != CUDA_SUCCESS) return {result};
            const auto data = bytes_at(name, strnlen(name, sizeof(name)));
            return {result, Bytes(data.begin(), data.end())};
        }
        case Operation::device_attribute: {
            const auto attribute = static_cast<CUdevice_attribute>(request.u32());
            request.finish();
            int value = 0;
            const auto result = driver_.device_attribute(&value, attribute, device_);
            return one_number(result, static_cast<uint32_t>(value));
        }
        case Operation::device_memory: {
            request.finish();
            size_t size = 0;
            const auto result = driver_.device_memory(&size, device_);
            return one_number(result, size);
        }
        default:
            return {CUDA_ERROR_NOT_SUPPORTED};
    }
}

Reply Session::context_request(Operation operation, Reader& request) {
    if (operation == Operation::create_context) {
        const unsigned int flags = request.u32();
        request.finish();
        if (context_) return {CUDA_ERROR_NOT_SUPPORTED};
        const auto result = driver_.create_context(&context_, flags, device_);
        if (result == CUDA_SUCCESS) context_id_ = next_handle_++;
        else context_ = nullptr;
        return one_number(result, context_id_);
    }

    const auto id = request.u64();
    request.finish();
    if (!context_ || id != context_id_) return {CUDA_ERROR_INVALID_CONTEXT};
    if (operation == Operation::destroy_context) return {close()};
    if (operation == Operation::synchronize_context) return {driver_.synchronize_context()};
    return {CUDA_SUCCESS};
}

CUresult Session::close() {
    if (!context_) return CUDA_SUCCESS;
    const auto result = driver_.destroy_context(context_);
    if (result == CUDA_SUCCESS) {
        context_ = nullptr;
        context_id_ = 0;
        allocations_.clear();
        functions_.clear();
        modules_.clear();
        streams_.clear();
    }
    return result;
}

Reply Session::stream_request(Operation operation, Reader& request) {
    if (operation == Operation::create_stream) {
        const unsigned int flags = request.u32();
        request.finish();
        const uint64_t id = next_handle_++;
        auto& stream = streams_[id];
        const auto result = driver_.create_stream(&stream, flags);
        if (result != CUDA_SUCCESS) streams_.erase(id);
        return one_number(result, id);
    }

    const auto id = request.u64();
    request.finish();
    if (id == 0 && operation == Operation::synchronize_stream) {
        return {driver_.synchronize_stream(nullptr)};
    }
    const auto stream = streams_.find(id);
    if (stream == streams_.end()) return {CUDA_ERROR_INVALID_HANDLE};
    if (operation == Operation::synchronize_stream) {
        return {driver_.synchronize_stream(stream->second)};
    }
    const auto result = driver_.destroy_stream(stream->second);
    if (result == CUDA_SUCCESS) streams_.erase(stream);
    return {result};
}

} // namespace relay
