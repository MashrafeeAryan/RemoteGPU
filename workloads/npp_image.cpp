#include "image_file.hpp"
#include "npp_context.hpp"

#include <iostream>
#include <memory>

namespace {

using images::check_cuda;
using images::check_npp;

struct FreePixels {
    void operator()(Npp8u* pointer) const { cudaFree(pointer); }
};

using Pixels = std::unique_ptr<Npp8u, FreePixels>;

Pixels allocate(std::size_t size) {
    Npp8u* pointer = nullptr;
    check_cuda(cudaMalloc(reinterpret_cast<void**>(&pointer), size), "allocate GPU pixels");
    return Pixels(pointer);
}

class Stream {
public:
    Stream() { check_cuda(cudaStreamCreate(&value), "create stream"); }
    ~Stream() { cudaStreamDestroy(value); }
    Stream(const Stream&) = delete;
    Stream& operator=(const Stream&) = delete;

    cudaStream_t value{};
};

images::Image resize_and_blur(const images::Image& source, int width, int height) {
    images::Image output{width, height, std::vector<std::uint8_t>(width * height)};
    Stream stream;
    const auto context = images::npp_context(stream.value);

    auto input = allocate(source.pixels.size());
    auto resized = allocate(output.pixels.size());
    auto blurred = allocate(output.pixels.size());
    check_cuda(cudaMemcpy(input.get(), source.pixels.data(), source.pixels.size(),
                          cudaMemcpyHostToDevice), "upload image");

    const NppiSize input_size{source.width, source.height};
    const NppiSize output_size{width, height};
    check_npp(nppiResize_8u_C1R_Ctx(
        input.get(), source.width, input_size, {0, 0, source.width, source.height},
        resized.get(), width, output_size, {0, 0, width, height}, NPPI_INTER_LINEAR, context
    ), "resize image");
    check_npp(nppiFilterBoxBorder_8u_C1R_Ctx(
        resized.get(), width, output_size, {0, 0}, blurred.get(), width, output_size,
        {3, 3}, {1, 1}, NPP_BORDER_REPLICATE, context
    ), "blur image");
    check_cuda(cudaStreamSynchronize(stream.value), "wait for image filters");
    check_cuda(cudaMemcpy(output.pixels.data(), blurred.get(), output.pixels.size(),
                          cudaMemcpyDeviceToHost), "download image");
    return output;
}

} // namespace

int main(int argc, char** argv) {
    if (argc != 5) {
        std::cerr << "Usage: npp-image INPUT.pgm OUTPUT.pgm WIDTH HEIGHT\n";
        return 2;
    }
    try {
        const int width = std::stoi(argv[3]);
        const int height = std::stoi(argv[4]);
        if (!images::usable_size(width, height)) throw std::runtime_error("Invalid output size.");
        images::write(argv[2], resize_and_blur(images::read(argv[1]), width, height));
        std::cout << "Saved the resized, blurred image to " << argv[2] << '\n';
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
