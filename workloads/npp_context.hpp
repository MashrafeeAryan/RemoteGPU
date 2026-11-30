#pragma once

#include <cuda_runtime.h>
#include <npp.h>
#include <stdexcept>
#include <string>

namespace images {

inline void check_cuda(cudaError_t result, const char* action) {
    if (result != cudaSuccess) {
        throw std::runtime_error(std::string(action) + ": " + cudaGetErrorString(result));
    }
}

inline void check_npp(NppStatus result, const char* action) {
    if (result < NPP_SUCCESS) {
        throw std::runtime_error(std::string(action) + ": NPP error " + std::to_string(result));
    }
}

inline NppStreamContext npp_context(cudaStream_t stream) {
    NppStreamContext context{};
    cudaDeviceProp device{};
    check_cuda(cudaGetDevice(&context.nCudaDeviceId), "find GPU");
    check_cuda(cudaGetDeviceProperties(&device, context.nCudaDeviceId), "read GPU details");
    context.hStream = stream;
    context.nMultiProcessorCount = device.multiProcessorCount;
    context.nMaxThreadsPerMultiProcessor = device.maxThreadsPerMultiProcessor;
    context.nMaxThreadsPerBlock = device.maxThreadsPerBlock;
    context.nSharedMemPerBlock = device.sharedMemPerBlock;
    context.nCudaDevAttrComputeCapabilityMajor = device.major;
    context.nCudaDevAttrComputeCapabilityMinor = device.minor;
    check_cuda(cudaStreamGetFlags(stream, &context.nStreamFlags), "read stream flags");
    return context;
}

} // namespace images
