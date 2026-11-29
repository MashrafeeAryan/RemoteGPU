#include "kernelrelay/cuda.h"

#include <charconv>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {

using Clock = std::chrono::steady_clock;

void check(CUresult result, std::string_view action) {
    if (result == CUDA_SUCCESS) return;
    const char* name = nullptr;
    cuGetErrorName(result, &name);
    throw std::runtime_error(std::string(action) + ": " +
                             (name ? name : "CUDA error") + " (" + std::to_string(result) + ")");
}

class Context {
public:
    explicit Context(CUdevice device) { check(cuCtxCreate(&handle_, 0, device), "create context"); }
    ~Context() { cuCtxDestroy(handle_); }
    Context(const Context&) = delete;
    Context& operator=(const Context&) = delete;

private:
    CUcontext handle_ = nullptr;
};

unsigned int positive_number(std::string_view input, unsigned int maximum) {
    unsigned int result = 0;
    const auto [end, error] = std::from_chars(input.data(), input.data() + input.size(), result);
    if (error != std::errc{} || end != input.data() + input.size() || result == 0 || result > maximum) {
        throw std::runtime_error("numeric argument is outside the supported range");
    }
    return result;
}

double milliseconds(Clock::time_point start, Clock::time_point end) {
    return std::chrono::duration<double, std::milli>(end - start).count();
}

void benchmark(const char* module_path, unsigned int count, unsigned int iterations) {
    const auto setup_start = Clock::now();
    check(cuInit(0), "initialize CUDA");
    CUdevice device{};
    check(cuDeviceGet(&device, 0), "select GPU");
    char device_name[256]{};
    check(cuDeviceGetName(device_name, sizeof(device_name), device), "read GPU name");
    Context context(device);

    CUmodule module{};
    CUfunction function{};
    check(cuModuleLoad(&module, module_path), "load vector-add module");
    check(cuModuleGetFunction(&function, module, "vector_add"), "find vector-add function");

    const size_t bytes = static_cast<size_t>(count) * sizeof(float);
    CUdeviceptr gpu_a{}, gpu_b{}, gpu_sum{};
    check(cuMemAlloc(&gpu_a, bytes), "allocate first input");
    check(cuMemAlloc(&gpu_b, bytes), "allocate second input");
    check(cuMemAlloc(&gpu_sum, bytes), "allocate output");
    const auto setup_end = Clock::now();

    std::vector<float> a(count), b(count), sum(count);
    for (size_t i = 0; i < count; ++i) {
        a[i] = static_cast<float>(i % 123);
        b[i] = static_cast<float>(i % 97);
    }

    const auto upload_start = Clock::now();
    check(cuMemcpyHtoD(gpu_a, a.data(), bytes), "upload first input");
    check(cuMemcpyHtoD(gpu_b, b.data(), bytes), "upload second input");
    const auto upload_end = Clock::now();

    constexpr unsigned int threads = 256;
    const unsigned int blocks = (count + threads - 1) / threads;
    void* arguments[] = {&gpu_a, &gpu_b, &gpu_sum, &count};
    const auto launch = [&] {
        check(cuLaunchKernel(function, blocks, 1, 1, threads, 1, 1, 0, nullptr, arguments, nullptr),
              "launch vector-add kernel");
    };

    launch();
    check(cuCtxSynchronize(), "complete warm-up");
    const auto compute_start = Clock::now();
    for (unsigned int i = 0; i < iterations; ++i) launch();
    check(cuCtxSynchronize(), "complete measured launches");
    const auto compute_end = Clock::now();

    check(cuMemcpyDtoH(sum.data(), gpu_sum, bytes), "download output");
    const auto download_end = Clock::now();

    double checksum = 0;
    for (size_t i = 0; i < count; ++i) {
        if (sum[i] != a[i] + b[i]) {
            throw std::runtime_error("incorrect result at element " + std::to_string(i));
        }
        checksum += sum[i];
    }

    std::cout << "Device: " << device_name << '\n'
              << "Verified " << count << " results; checksum " << std::fixed << std::setprecision(0)
              << checksum << '\n' << std::setprecision(3)
              << "Setup (ms): " << milliseconds(setup_start, setup_end) << '\n'
              << "Upload two arrays (ms): " << milliseconds(upload_start, upload_end) << '\n'
              << "Launch and synchronize " << iterations << " kernels (ms): "
              << milliseconds(compute_start, compute_end) << '\n'
              << "Download one array (ms): " << milliseconds(compute_end, download_end) << '\n';
    check(cuMemFree(gpu_a), "release first input");
    check(cuMemFree(gpu_b), "release second input");
    check(cuMemFree(gpu_sum), "release output");
    check(cuModuleUnload(module), "unload module");
}

} // namespace

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--help") {
        std::cout << "Usage: kernelrelay-benchmark [PTX_FILE] [ELEMENTS] [ITERATIONS]\n";
        return 0;
    }
    try {
        if (argc > 4) throw std::runtime_error("too many arguments; use --help");
        benchmark(argc > 1 ? argv[1] : "examples/vector_add.ptx",
                  argc > 2 ? positive_number(argv[2], 64U * 1024 * 1024) : 1024U * 1024,
                  argc > 3 ? positive_number(argv[3], 1000000) : 100);
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
