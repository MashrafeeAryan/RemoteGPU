#pragma once

#include <cstdint>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace images {

struct Image {
    int width;
    int height;
    std::vector<std::uint8_t> pixels;
};

inline bool usable_size(int width, int height) {
    return width > 0 && height > 0 && width <= 8192 && height <= 8192;
}

inline Image read(const std::filesystem::path& path) {
    std::ifstream file(path, std::ios::binary);
    std::string format;
    int width = 0;
    int height = 0;
    int maximum = 0;
    file >> format >> width >> height >> maximum;
    const int separator = file.get();
    if (!file || format != "P5" || maximum != 255 ||
        !usable_size(width, height) || (separator != '\n' && separator != ' ')) {
        throw std::runtime_error("Use an 8-bit P5 grayscale image without header comments.");
    }
    Image image{width, height, std::vector<std::uint8_t>(width * height)};
    if (!file.read(reinterpret_cast<char*>(image.pixels.data()), image.pixels.size())) {
        throw std::runtime_error("The image file ended before all pixels were read.");
    }
    return image;
}

inline void write(const std::filesystem::path& path, const Image& image) {
    std::ofstream file(path, std::ios::binary);
    file << "P5\n" << image.width << ' ' << image.height << "\n255\n";
    file.write(reinterpret_cast<const char*>(image.pixels.data()), image.pixels.size());
    file.close();
    if (!file) throw std::runtime_error("Could not write the output image.");
}

} // namespace images
