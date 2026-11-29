#pragma once

#include "kernelrelay/cuda.h"

namespace relay {

class Driver {
public:
    Driver();
    ~Driver();
    Driver(const Driver&) = delete;
    Driver& operator=(const Driver&) = delete;

    decltype(&cuInit) initialize;
    decltype(&cuDriverGetVersion) version;
    decltype(&cuDeviceGet) get_device;
    decltype(&cuDeviceGetName) device_name;
    decltype(&cuDeviceGetAttribute) device_attribute;
    decltype(&cuDeviceTotalMem_v2) device_memory;
    decltype(&cuCtxCreate_v2) create_context;
    decltype(&cuCtxDestroy_v2) destroy_context;
    decltype(&cuCtxSynchronize) synchronize_context;
    decltype(&cuMemAlloc_v2) allocate_memory;
    decltype(&cuMemFree_v2) free_memory;
    decltype(&cuMemGetInfo_v2) memory_info;
    decltype(&cuMemcpyHtoD_v2) upload_memory;
    decltype(&cuMemcpyDtoH_v2) download_memory;
    decltype(&cuMemcpyDtoD_v2) copy_memory;
    decltype(&cuMemsetD8_v2) fill_bytes;
    decltype(&cuMemsetD32_v2) fill_words;
    decltype(&cuModuleLoadData) load_module;
    decltype(&cuModuleUnload) unload_module;
    decltype(&cuModuleGetFunction) find_function;
    decltype(&cuFuncGetParamInfo) parameter_info;
    decltype(&cuLaunchKernel) launch_kernel;
    decltype(&cuStreamCreate) create_stream;
    decltype(&cuStreamSynchronize) synchronize_stream;
    decltype(&cuStreamDestroy_v2) destroy_stream;
    decltype(&cuGetErrorName) error_name;

private:
    void* library_;
};

} // namespace relay
