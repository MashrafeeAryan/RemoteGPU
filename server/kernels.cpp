#include "session.hpp"

#include <algorithm>
#include <array>
#include <cstring>

namespace relay {

Reply Session::kernel_request(Operation operation, Reader& request) {
    switch (operation) {
        case Operation::load_module: {
            auto image = request.bytes(request.remaining());
            if (!image.empty() && image.back() == 0) image = image.first(image.size() - 1);
            if (image.empty() || std::ranges::find(image, 0) != image.end()) {
                return {CUDA_ERROR_INVALID_IMAGE};
            }
            const auto first = std::ranges::find_if_not(image, [](uint8_t byte) {
                return byte == ' ' || byte == '\t' || byte == '\r' || byte == '\n';
            });
            if (first == image.end() || (*first != '.' && *first != '/')) {
                return {CUDA_ERROR_INVALID_IMAGE};
            }
            Bytes terminated(image.begin(), image.end());
            terminated.push_back(0);
            const auto id = next_handle_++;
            auto& module = modules_[id];
            const auto result = driver_.load_module(&module, terminated.data());
            if (result != CUDA_SUCCESS) modules_.erase(id);
            return one_number(result, id);
        }
        case Operation::unload_module: {
            const auto id = request.u64();
            request.finish();
            const auto module = modules_.find(id);
            if (module == modules_.end()) return {CUDA_ERROR_INVALID_HANDLE};
            const auto result = driver_.unload_module(module->second);
            if (result == CUDA_SUCCESS) {
                std::erase_if(functions_, [id](const auto& item) { return item.second.module == id; });
                modules_.erase(module);
            }
            return {result};
        }
        case Operation::find_function:
            return find_function(request);
        case Operation::launch_kernel:
            return launch_kernel(request);
        default:
            return {CUDA_ERROR_NOT_SUPPORTED};
    }
}

Reply Session::find_function(Reader& request) {
    const auto module_id = request.u64();
    const auto name_bytes = request.bytes(request.remaining());
    if (name_bytes.empty() || name_bytes.size() > max_name_size ||
        std::ranges::find(name_bytes, 0) != name_bytes.end()) {
        return {CUDA_ERROR_INVALID_VALUE};
    }
    const auto module = modules_.find(module_id);
    if (module == modules_.end()) return {CUDA_ERROR_INVALID_HANDLE};

    const std::string name(name_bytes.begin(), name_bytes.end());
    CUfunction native = nullptr;
    const auto result = driver_.find_function(&native, module->second, name.c_str());
    if (result != CUDA_SUCCESS) return {result};
    Function function{native, module_id, {}};
    for (size_t index = 0; index <= max_kernel_params; ++index) {
        Parameter parameter{};
        const auto status = driver_.parameter_info(native, index, &parameter.offset, &parameter.size);
        if (status == CUDA_ERROR_INVALID_VALUE) break;
        if (status != CUDA_SUCCESS) return {status};
        if (index == max_kernel_params || parameter.offset > max_kernel_param_bytes ||
            parameter.size == 0 || parameter.size > max_kernel_param_bytes - parameter.offset) {
            return {CUDA_ERROR_NOT_SUPPORTED};
        }
        function.parameters.push_back(parameter);
    }

    const auto id = next_handle_++;
    Writer reply;
    reply.u64(id);
    reply.u32(function.parameters.size());
    for (const auto& parameter : function.parameters) {
        reply.u32(parameter.offset);
        reply.u32(parameter.size);
    }
    functions_.emplace(id, std::move(function));
    return {CUDA_SUCCESS, reply.take()};
}

Reply Session::launch_kernel(Reader& request) {
    const auto id = request.u64();
    const auto stream_id = request.u64();
    const auto function = functions_.find(id);
    if (function == functions_.end()) return {CUDA_ERROR_INVALID_HANDLE};

    CUstream stream = nullptr;
    if (stream_id != 0) {
        const auto item = streams_.find(stream_id);
        if (item == streams_.end()) return {CUDA_ERROR_INVALID_HANDLE};
        stream = item->second;
    }
    std::array<unsigned int, 3> grid{}, block{};
    for (auto& dimension : grid) dimension = request.u32();
    for (auto& dimension : block) dimension = request.u32();
    const auto shared_bytes = request.u32();

    std::vector<void*> parameters;
    parameters.reserve(function->second.parameters.size());
    alignas(16) std::array<uint8_t, max_kernel_param_bytes> arguments;
    for (const auto& parameter : function->second.parameters) {
        const auto data = request.bytes(parameter.size);
        auto* destination = arguments.data() + parameter.offset;
        std::memcpy(destination, data.data(), parameter.size);
        parameters.push_back(destination);
    }
    request.finish();

    return {driver_.launch_kernel(function->second.native, grid[0], grid[1], grid[2],
                                  block[0], block[1], block[2], shared_bytes, stream,
                                  parameters.empty() ? nullptr : parameters.data(), nullptr)};
}

} // namespace relay
