#include "client.hpp"

#include <charconv>
#include <cstdlib>
#include <string_view>

namespace relay {

static_assert(sizeof(void*) == 8 && sizeof(size_t) == 8);
thread_local uint64_t current_context = 0;

Client& client() {
    static Client connection;
    return connection;
}

CUresult Client::initialize() {
    if (socket_) return CUDA_SUCCESS;
    if (connected_before_) return CUDA_ERROR_DEINITIALIZED;

    const char* host = std::getenv("KERNELRELAY_HOST");
    const char* configured_port = std::getenv("KERNELRELAY_PORT");
    uint16_t port = 48555;
    if (configured_port) {
        const std::string_view value(configured_port);
        const auto [end, error] = std::from_chars(value.data(), value.data() + value.size(), port);
        if (error != std::errc{} || end != value.data() + value.size() || port == 0) {
            throw std::runtime_error("KERNELRELAY_PORT must be between 1 and 65535");
        }
    }
    auto connection = connect_tcp(host ? host : "127.0.0.1", port);
    const auto hello = receive_frame(connection);
    if (!hello || hello->operation != Operation::hello || !hello->payload.empty() ||
        hello->status > CUDA_ERROR_UNKNOWN) {
        throw ProtocolError("invalid greeting from the GPU server");
    }
    if (status(*hello) == CUDA_SUCCESS) {
        socket_ = std::move(connection);
        connected_before_ = true;
    }
    return status(*hello);
}

CUresult Client::session_status() const {
    if (socket_) return CUDA_SUCCESS;
    return connected_before_ ? CUDA_ERROR_DEINITIALIZED : CUDA_ERROR_NOT_INITIALIZED;
}

Frame Client::request(Operation operation, const Writer& data) {
    if (!socket_) return {operation, static_cast<uint32_t>(session_status()), {}};
    send_frame(socket_, operation, 0, data.data());
    auto reply = receive_frame(socket_);
    if (!reply || reply->operation != operation || reply->status > CUDA_ERROR_UNKNOWN ||
        (reply->status != CUDA_SUCCESS && !reply->payload.empty())) {
        throw ProtocolError("invalid or missing reply; the CUDA session is closed");
    }
    return std::move(*reply);
}

} // namespace relay
