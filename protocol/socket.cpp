#include "socket.hpp"

#include <arpa/inet.h>
#include <cerrno>
#include <fcntl.h>
#include <memory>
#include <netdb.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <sys/socket.h>
#include <system_error>
#include <unistd.h>
#include <utility>

namespace relay {
namespace {

[[noreturn]] void socket_error(const char* action) {
    throw std::system_error(errno, std::generic_category(), action);
}

void send_all(int fd, ByteView data) {
    while (!data.empty()) {
        const auto count = send(fd, data.data(), data.size(), MSG_NOSIGNAL);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) socket_error("send");
        data = data.subspan(static_cast<size_t>(count));
    }
}

bool read_all(int fd, std::span<uint8_t> data, bool allow_eof = false) {
    bool first_read = true;
    while (!data.empty()) {
        const auto count = recv(fd, data.data(), data.size(), 0);
        if (count < 0 && errno == EINTR) continue;
        if (count < 0) socket_error("receive");
        if (count == 0) {
            if (allow_eof && first_read) return false;
            throw ProtocolError("peer closed during a message");
        }
        first_read = false;
        data = data.subspan(static_cast<size_t>(count));
    }
    return true;
}

bool connect_with_timeout(int fd, const addrinfo& address) {
    if (connect(fd, address.ai_addr, address.ai_addrlen) == 0) return true;
    if (errno != EINPROGRESS) return false;

    pollfd ready{fd, POLLOUT, 0};
    int count;
    do {
        count = poll(&ready, 1, 5000);
    } while (count < 0 && errno == EINTR);
    if (count < 0) return false;
    if (count == 0) {
        errno = ETIMEDOUT;
        return false;
    }
    int error = 0;
    socklen_t size = sizeof(error);
    if (getsockopt(fd, SOL_SOCKET, SO_ERROR, &error, &size) < 0) return false;
    errno = error;
    return error == 0;
}

} // namespace

Socket::~Socket() {
    if (*this) close(fd_);
}

Socket::Socket(Socket&& other) noexcept : fd_(other.release()) {}

Socket& Socket::operator=(Socket&& other) noexcept {
    if (this != &other) {
        if (*this) close(fd_);
        fd_ = other.release();
    }
    return *this;
}

int Socket::release() { return std::exchange(fd_, -1); }

void Socket::shutdown() const {
    if (*this) ::shutdown(fd_, SHUT_RDWR);
}

void Socket::no_delay() const {
    int on = 1;
    if (setsockopt(fd_, IPPROTO_TCP, TCP_NODELAY, &on, sizeof(on)) < 0) {
        socket_error("set TCP_NODELAY");
    }
}

Socket connect_tcp(const std::string& host, uint16_t port) {
    addrinfo hints{};
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    addrinfo* list = nullptr;
    const int result = getaddrinfo(host.c_str(), std::to_string(port).c_str(), &hints, &list);
    if (result != 0) throw std::runtime_error(gai_strerror(result));
    std::unique_ptr<addrinfo, decltype(&freeaddrinfo)> addresses(list, freeaddrinfo);
    int last_error = EHOSTUNREACH;
    for (auto* item = list; item; item = item->ai_next) {
        Socket socket(::socket(item->ai_family, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK,
                               item->ai_protocol));
        if (!socket || !connect_with_timeout(socket.fd(), *item)) {
            last_error = errno;
            continue;
        }
        if (fcntl(socket.fd(), F_SETFL, 0) < 0) socket_error("restore blocking socket");
        socket.no_delay();
        return socket;
    }
    throw std::system_error(last_error, std::generic_category(), "connect to KernelRelay");
}

Socket listen_loopback(uint16_t port) {
    Socket socket(::socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0));
    if (!socket) socket_error("create server socket");
    int on = 1;
    if (setsockopt(socket.fd(), SOL_SOCKET, SO_REUSEADDR, &on, sizeof(on)) < 0) {
        socket_error("set SO_REUSEADDR");
    }
    sockaddr_in address{};
    address.sin_family = AF_INET;
    address.sin_port = htons(port);
    address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (bind(socket.fd(), reinterpret_cast<sockaddr*>(&address), sizeof(address)) < 0) {
        socket_error("bind loopback listener");
    }
    if (listen(socket.fd(), 64) < 0) socket_error("listen");
    return socket;
}

Socket accept_client(const Socket& listener) {
    int fd;
    do {
        fd = accept4(listener.fd(), nullptr, nullptr, SOCK_CLOEXEC);
    } while (fd < 0 && errno == EINTR);
    if (fd < 0) socket_error("accept");
    Socket socket(fd);
    socket.no_delay();
    return socket;
}

uint16_t bound_port(const Socket& listener) {
    sockaddr_in address{};
    socklen_t length = sizeof(address);
    if (getsockname(listener.fd(), reinterpret_cast<sockaddr*>(&address), &length) < 0) {
        socket_error("get listening port");
    }
    return ntohs(address.sin_port);
}

void send_frame(const Socket& socket, Operation operation, uint32_t status, ByteView payload) {
    if (payload.size() > max_payload) throw ProtocolError("message exceeds the size limit");
    Writer header;
    header.u32(protocol_magic);
    header.u32(protocol_version);
    header.u32(static_cast<uint32_t>(operation));
    header.u32(status);
    header.u32(static_cast<uint32_t>(payload.size()));
    send_all(socket.fd(), header.data());
    send_all(socket.fd(), payload);
}

std::optional<Frame> receive_frame(const Socket& socket) {
    uint8_t header[20];
    if (!read_all(socket.fd(), header, true)) return std::nullopt;
    Reader reader(header);
    if (reader.u32() != protocol_magic || reader.u32() != protocol_version) {
        throw ProtocolError("incorrect KernelRelay protocol version");
    }
    const auto operation = static_cast<Operation>(reader.u32());
    const auto status = reader.u32();
    const auto size = reader.u32();
    if (size > max_payload) throw ProtocolError("message exceeds the size limit");
    Frame frame{operation, status, Bytes(size)};
    read_all(socket.fd(), frame.payload);
    return frame;
}

} // namespace relay
