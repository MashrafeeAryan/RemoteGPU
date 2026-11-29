#include "client.hpp"

#include <algorithm>
#include <cstring>
#include <fstream>
#include <string_view>

using namespace relay;

namespace {

CUresult load_module(Client& connection, CUmodule& module, ByteView image) {
    if (image.empty() || image.size() > max_module_size) return CUDA_ERROR_INVALID_VALUE;
    auto request = context_request();
    request.bytes(image);
    uint64_t id = 0;
    const auto result = read_number(connection.request(Operation::load_module, request), id);
    if (result == CUDA_SUCCESS) module = handle_from_id<CUmodule>(id);
    return result;
}

uint64_t stream_id(CUstream stream) {
    const auto id = handle_id(stream);
    return id == 1 ? 0 : id; // CUDA's explicit legacy stream is the default stream here.
}

} // namespace

CUresult cuModuleLoad(CUmodule* module, const char* path) {
    if (!module || !path) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        std::ifstream file(path, std::ios::binary | std::ios::ate);
        if (!file) return CUDA_ERROR_FILE_NOT_FOUND;
        const auto size = file.tellg();
        if (size <= 0 || size > static_cast<std::streamoff>(max_module_size)) {
            return CUDA_ERROR_INVALID_IMAGE;
        }
        Bytes image(static_cast<size_t>(size));
        file.seekg(0);
        if (!file.read(reinterpret_cast<char*>(image.data()), size)) {
            return CUDA_ERROR_OPERATING_SYSTEM;
        }
        return load_module(connection, *module, image);
    });
}

CUresult cuModuleLoadData(CUmodule* module, const void* image) {
    if (!module || !image) return CUDA_ERROR_INVALID_VALUE;
    // The Driver API doesn't pass a byte count. Accept NUL-terminated PTX here.
    const auto* text = static_cast<const char*>(image);
    if (*text != '.' && *text != '/' && *text != ' ' && *text != '\t' &&
        *text != '\r' && *text != '\n') {
        return CUDA_ERROR_NOT_SUPPORTED;
    }
    const auto length = strnlen(text, max_module_size + 1);
    return api([&](Client& connection) {
        return load_module(connection, *module, bytes_at(text, length));
    });
}

CUresult cuModuleUnload(CUmodule module) {
    return api([&](Client& connection) {
        const auto id = handle_id(module);
        auto request = context_request();
        request.u64(id);
        const auto result = status(connection.request(Operation::unload_module, request));
        if (result == CUDA_SUCCESS) {
            std::erase_if(connection.functions, [id](const auto& item) {
                return item.second.module == id;
            });
        }
        return result;
    });
}

CUresult cuModuleGetFunction(CUfunction* function, CUmodule module, const char* name) {
    if (!function || !name) return CUDA_ERROR_INVALID_VALUE;
    const auto length = strnlen(name, max_name_size + 1);
    if (length == 0 || length > max_name_size) return CUDA_ERROR_INVALID_VALUE;

    return api([&](Client& connection) {
        const auto module_id = handle_id(module);
        auto request = context_request();
        request.u64(module_id);
        request.bytes(bytes_at(name, length));
        const auto reply = connection.request(Operation::find_function, request);
        if (status(reply) != CUDA_SUCCESS) return status(reply);

        Reader data(reply.payload);
        const auto id = data.u64();
        const auto count = data.u32();
        if (count > max_kernel_params || id == 0) throw ProtocolError("invalid kernel metadata");
        Function info{module_id, {}};
        info.parameters.reserve(count);
        for (unsigned int index = 0; index < count; ++index) {
            Parameter parameter{data.u32(), data.u32()};
            if (parameter.offset > max_kernel_param_bytes || parameter.size == 0 ||
                parameter.size > max_kernel_param_bytes - parameter.offset) {
                throw ProtocolError("invalid kernel parameter size");
            }
            info.parameters.push_back(parameter);
        }
        data.finish();
        connection.functions.emplace(id, std::move(info));
        *function = handle_from_id<CUfunction>(id);
        return CUDA_SUCCESS;
    });
}

CUresult cuFuncGetParamInfo(CUfunction function, size_t index, size_t* offset, size_t* size) {
    if (!offset || !size) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        const auto found = connection.functions.find(handle_id(function));
        if (found == connection.functions.end()) return CUDA_ERROR_INVALID_HANDLE;
        if (index >= found->second.parameters.size()) return CUDA_ERROR_INVALID_VALUE;
        const auto result = status(connection.request(Operation::check_context, context_request()));
        if (result != CUDA_SUCCESS) return result;
        const auto& parameter = found->second.parameters[index];
        *offset = parameter.offset;
        *size = parameter.size;
        return CUDA_SUCCESS;
    });
}

CUresult cuLaunchKernel(CUfunction function,
                       unsigned int grid_x, unsigned int grid_y, unsigned int grid_z,
                       unsigned int block_x, unsigned int block_y, unsigned int block_z,
                       unsigned int shared_bytes, CUstream stream, void** parameters, void** extra) {
    if (extra || handle_id(stream) == 2) return CUDA_ERROR_NOT_SUPPORTED;
    return api([&](Client& connection) {
        const auto id = handle_id(function);
        const auto found = connection.functions.find(id);
        if (found == connection.functions.end()) return CUDA_ERROR_INVALID_HANDLE;

        auto request = context_request();
        request.u64(id);
        request.u64(stream_id(stream));
        for (auto dimension : {grid_x, grid_y, grid_z, block_x, block_y, block_z}) {
            request.u32(dimension);
        }
        request.u32(shared_bytes);

        const auto& layout = found->second.parameters;
        for (size_t index = 0; index < layout.size(); ++index) {
            if (!parameters || !parameters[index]) return CUDA_ERROR_INVALID_VALUE;
            request.bytes(bytes_at(parameters[index], layout[index].size));
        }
        return status(connection.request(Operation::launch_kernel, request));
    });
}

CUresult cuStreamCreate(CUstream* stream, unsigned int flags) {
    if (!stream) return CUDA_ERROR_INVALID_VALUE;
    return api([&](Client& connection) {
        auto request = context_request();
        request.u32(flags);
        uint64_t id = 0;
        const auto result = read_number(connection.request(Operation::create_stream, request), id);
        if (result == CUDA_SUCCESS) *stream = handle_from_id<CUstream>(id);
        return result;
    });
}

CUresult cuStreamSynchronize(CUstream stream) {
    if (handle_id(stream) == 2) return CUDA_ERROR_NOT_SUPPORTED;
    return api([&](Client& connection) {
        auto request = context_request();
        request.u64(stream_id(stream));
        return status(connection.request(Operation::synchronize_stream, request));
    });
}

CUresult cuStreamDestroy_v2(CUstream stream) {
    if (handle_id(stream) < 3) return CUDA_ERROR_INVALID_HANDLE;
    return api([&](Client& connection) {
        auto request = context_request();
        request.u64(handle_id(stream));
        return status(connection.request(Operation::destroy_stream, request));
    });
}
