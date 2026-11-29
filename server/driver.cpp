#include "driver.hpp"

#include <dlfcn.h>
#include <stdexcept>
#include <string>

namespace relay {
namespace {

template <typename Function>
Function symbol(void* library, const char* name) {
    auto* address = dlsym(library, name);
    if (!address) throw std::runtime_error(std::string("missing CUDA driver symbol ") + name);
    return reinterpret_cast<Function>(address);
}

} // namespace

Driver::Driver() : library_(dlopen("libcuda.so.1", RTLD_NOW | RTLD_LOCAL)) {
    if (!library_) throw std::runtime_error(std::string("load NVIDIA Driver API: ") + dlerror());
    try {
        initialize = symbol<decltype(initialize)>(library_, "cuInit");
        version = symbol<decltype(version)>(library_, "cuDriverGetVersion");
        get_device = symbol<decltype(get_device)>(library_, "cuDeviceGet");
        device_name = symbol<decltype(device_name)>(library_, "cuDeviceGetName");
        device_attribute = symbol<decltype(device_attribute)>(library_, "cuDeviceGetAttribute");
        device_memory = symbol<decltype(device_memory)>(library_, "cuDeviceTotalMem_v2");
        create_context = symbol<decltype(create_context)>(library_, "cuCtxCreate_v2");
        destroy_context = symbol<decltype(destroy_context)>(library_, "cuCtxDestroy_v2");
        synchronize_context = symbol<decltype(synchronize_context)>(library_, "cuCtxSynchronize");
        allocate_memory = symbol<decltype(allocate_memory)>(library_, "cuMemAlloc_v2");
        free_memory = symbol<decltype(free_memory)>(library_, "cuMemFree_v2");
        memory_info = symbol<decltype(memory_info)>(library_, "cuMemGetInfo_v2");
        upload_memory = symbol<decltype(upload_memory)>(library_, "cuMemcpyHtoD_v2");
        download_memory = symbol<decltype(download_memory)>(library_, "cuMemcpyDtoH_v2");
        copy_memory = symbol<decltype(copy_memory)>(library_, "cuMemcpyDtoD_v2");
        fill_bytes = symbol<decltype(fill_bytes)>(library_, "cuMemsetD8_v2");
        fill_words = symbol<decltype(fill_words)>(library_, "cuMemsetD32_v2");
        load_module = symbol<decltype(load_module)>(library_, "cuModuleLoadData");
        unload_module = symbol<decltype(unload_module)>(library_, "cuModuleUnload");
        find_function = symbol<decltype(find_function)>(library_, "cuModuleGetFunction");
        parameter_info = symbol<decltype(parameter_info)>(library_, "cuFuncGetParamInfo");
        launch_kernel = symbol<decltype(launch_kernel)>(library_, "cuLaunchKernel");
        create_stream = symbol<decltype(create_stream)>(library_, "cuStreamCreate");
        synchronize_stream = symbol<decltype(synchronize_stream)>(library_, "cuStreamSynchronize");
        destroy_stream = symbol<decltype(destroy_stream)>(library_, "cuStreamDestroy_v2");
        error_name = symbol<decltype(error_name)>(library_, "cuGetErrorName");
    } catch (...) {
        dlclose(library_);
        throw;
    }
}

Driver::~Driver() { dlclose(library_); }

} // namespace relay
