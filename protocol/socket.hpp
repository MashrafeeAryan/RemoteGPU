#pragma once

#include "messages.hpp"

#include <optional>
#include <string>

namespace relay {

class Socket {
public:
    explicit Socket(int fd = -1) : fd_(fd) {}
    ~Socket();
    Socket(Socket&& other) noexcept;
    Socket& operator=(Socket&& other) noexcept;

    int fd() const { return fd_; }
    int release();
    explicit operator bool() const { return fd_ >= 0; }
    void shutdown() const;
    void no_delay() const;

private:
    int fd_;
};

Socket connect_tcp(const std::string& host, uint16_t port);
Socket listen_loopback(uint16_t port);
Socket accept_client(const Socket& listener);
uint16_t bound_port(const Socket& listener);
void send_frame(const Socket& socket, Operation operation, uint32_t status, ByteView payload = {});
std::optional<Frame> receive_frame(const Socket& socket);

} // namespace relay
