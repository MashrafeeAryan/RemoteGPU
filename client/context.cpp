#include "client.hpp"

#include <algorithm>
#include <cstring>

using namespace relay;

CUresult cuInit(unsigned int flags) {
    if (flags != 0) return CUDA_ERROR_INVALID_VALUE;
    return api([](Client& connection) { return connection.initialize(); });
}

CUresult cuDriverGetVersion(int* version) {
    if (!version) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        return read_number(connection.request(Operation::driver_version), *version);
    });
}

CUresult cuDeviceGetCount(int* count) {
    if (!count) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        const auto result = connection.session_status();
        if (result == CUDA_SUCCESS) *count = 1;
        return result;
    });
}

CUresult cuDeviceGet(CUdevice* device, int ordinal) {
    if (!device) return CUDA_ERROR_INVALID_VALUE;
    if (ordinal != 0) return CUDA_ERROR_INVALID_DEVICE;
    return api([&](Client& connection) {
        const auto result = connection.session_status();
        if (result == CUDA_SUCCESS) *device = 0;
        return result;
    });
}

CUresult cuDeviceGetName(char* name, int length, CUdevice device) {
    if (!name || length <= 0) return CUDA_ERROR_INVALID_VALUE;
    if (device != 0) return CUDA_ERROR_INVALID_DEVICE;
    return api([&](Client& connection) {
        const auto reply = connection.request(Operation::device_name);
        if (status(reply) == CUDA_SUCCESS) {
            const auto count = std::min(reply.payload.size(), static_cast<size_t>(length - 1));
            if (count != 0) std::memcpy(name, reply.payload.data(), count);
            name[count] = '\0';
        }
        return status(reply);
    });
}

CUresult cuDeviceGetAttribute(int* value, CUdevice_attribute attribute, CUdevice device) {
    if (!value) return CUDA_ERROR_INVALID_VALUE;
    if (device != 0) return CUDA_ERROR_INVALID_DEVICE;
    return api([&](Client& connection) {
        Writer request;
        request.u32(attribute);
        return read_number(connection.request(Operation::device_attribute, request), *value);
    });
}

CUresult cuDeviceTotalMem_v2(size_t* bytes, CUdevice device) {
    if (!bytes) return CUDA_ERROR_INVALID_VALUE;
    if (device != 0) return CUDA_ERROR_INVALID_DEVICE;
    return api([&](Client& connection) {
        return read_number(connection.request(Operation::device_memory), *bytes);
    });
}

CUresult cuCtxCreate_v2(CUcontext* context, unsigned int flags, CUdevice device) {
    if (!context) return CUDA_ERROR_INVALID_VALUE;
    if (device != 0) return CUDA_ERROR_INVALID_DEVICE;
    return api([&](Client& connection) {
        Writer request;
        request.u32(flags);
        uint64_t id = 0;
        const auto result = read_number(connection.request(Operation::create_context, request), id);
        if (result == CUDA_SUCCESS) {
            current_context = id;
            *context = handle_from_id<CUcontext>(id);
        }
        return result;
    });
}

CUresult cuCtxDestroy_v2(CUcontext context) {
    return api([&](Client& connection) {
        const auto id = handle_id(context);
        Writer request;
        request.u64(id);
        const auto result = status(connection.request(Operation::destroy_context, request));
        if (result == CUDA_SUCCESS) {
            connection.functions.clear();
            if (current_context == id) current_context = 0;
        }
        return result;
    });
}

CUresult cuCtxSetCurrent(CUcontext context) {
    return api([&](Client& connection) {
        const auto id = handle_id(context);
        if (id != 0) {
            Writer request;
            request.u64(id);
            const auto result = status(connection.request(Operation::check_context, request));
            if (result != CUDA_SUCCESS) return result;
        } else if (connection.session_status() != CUDA_SUCCESS) {
            return connection.session_status();
        }
        current_context = id;
        return CUDA_SUCCESS;
    });
}

CUresult cuCtxGetCurrent(CUcontext* context) {
    if (!context) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        const auto result = status(connection.request(Operation::check_context, context_request()));
        if (result == CUDA_ERROR_INVALID_CONTEXT) current_context = 0;
        else if (result != CUDA_SUCCESS) return result;
        *context = handle_from_id<CUcontext>(current_context);
        return CUDA_SUCCESS;
    });
}

CUresult cuCtxGetDevice(CUdevice* device) {
    if (!device) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        const auto result = status(connection.request(Operation::check_context, context_request()));
        if (result == CUDA_SUCCESS) *device = 0;
        return result;
    });
}

CUresult cuCtxSynchronize() {
    return api([](Client& connection) {
        return status(connection.request(Operation::synchronize_context, context_request()));
    });
}
