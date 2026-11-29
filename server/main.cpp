#include "session.hpp"
#include "protocol/socket.hpp"

#include <atomic>
#include <charconv>
#include <csignal>
#include <fcntl.h>
#include <iostream>
#include <limits>
#include <poll.h>
#include <string_view>
#include <sys/signalfd.h>
#include <thread>

namespace {

using namespace relay;

struct Options {
    uint16_t port = 48555;
    int device = 0;
};

unsigned int number(std::string_view value, unsigned int maximum) {
    unsigned int result = 0;
    const auto [end, error] = std::from_chars(value.data(), value.data() + value.size(), result);
    if (error != std::errc{} || end != value.data() + value.size() || result > maximum) {
        throw std::runtime_error("invalid numeric option");
    }
    return result;
}

Options parse_options(int argc, char** argv) {
    Options options;
    for (int index = 1; index < argc; index += 2) {
        if (index + 1 == argc) throw std::runtime_error("missing value for server option");
        const std::string_view option = argv[index];
        if (option == "--port") options.port = number(argv[index + 1], 65535);
        else if (option == "--device") {
            options.device = number(argv[index + 1], std::numeric_limits<int>::max());
        } else {
            throw std::runtime_error("unknown option: " + std::string(option));
        }
    }
    return options;
}

Socket watch_signals() {
    sigset_t signals;
    sigemptyset(&signals);
    sigaddset(&signals, SIGINT);
    sigaddset(&signals, SIGTERM);
    const int result = pthread_sigmask(SIG_BLOCK, &signals, nullptr);
    if (result != 0) throw std::system_error(result, std::generic_category(), "block signals");
    Socket socket(signalfd(-1, &signals, SFD_CLOEXEC));
    if (!socket) throw std::system_error(errno, std::generic_category(), "watch shutdown signals");
    return socket;
}

void check_cuda(const Driver& driver, CUresult result, const char* action) {
    if (result == CUDA_SUCCESS) return;
    const char* name = nullptr;
    driver.error_name(result, &name);
    throw std::runtime_error(std::string(action) + ": " +
                             (name ? name : std::to_string(result)));
}

enum class WorkerState { ready, busy, failed };

void serve_session(Socket client, const Driver& driver, CUdevice device,
                   std::atomic<WorkerState>& state) {
    Session session(driver, device);
    try {
        send_frame(client, Operation::hello, CUDA_SUCCESS);
        while (auto request = receive_frame(client)) {
            if (request->status != 0 || request->operation == Operation::hello) {
                throw ProtocolError("invalid request header");
            }
            const auto reply = session.handle(request->operation, request->payload);
            send_frame(client, request->operation, reply.result, reply.data);
        }
    } catch (const std::exception& error) {
        std::cerr << "KernelRelay session ended: " << error.what() << '\n';
    }

    const auto cleaned = session.close();
    if (cleaned != CUDA_SUCCESS) {
        std::cerr << "KernelRelay could not destroy a CUDA context (" << cleaned
                  << "). Restart the server before reusing this GPU.\n";
    }
    state = cleaned == CUDA_SUCCESS ? WorkerState::ready : WorkerState::failed;
    client.shutdown();
}

void run(const Options& options) {
    auto signals = watch_signals();
    const Driver driver;
    check_cuda(driver, driver.initialize(0), "initialize NVIDIA driver");
    CUdevice device = 0;
    check_cuda(driver, driver.get_device(&device, options.device), "select NVIDIA GPU");

    const auto listener = listen_loopback(options.port);
    std::cout << "KernelRelay listening on 127.0.0.1:" << bound_port(listener)
              << " (GPU " << options.device << ")" << std::endl;

    std::atomic state{WorkerState::ready};
    Socket active_connection;
    std::thread worker;
    try {
        pollfd watch[] = {{signals.fd(), POLLIN, 0}, {listener.fd(), POLLIN, 0}};
        while (true) {
            if (poll(watch, 2, -1) < 0) {
                if (errno == EINTR) continue;
                throw std::system_error(errno, std::generic_category(), "wait for clients");
            }
            if (watch[0].revents & POLLIN) break;
            if (!(watch[1].revents & POLLIN)) continue;

            auto client = accept_client(listener);
            const auto availability = state.load();
            if (availability != WorkerState::ready) {
                try {
                    const auto result = availability == WorkerState::busy
                        ? CUDA_ERROR_NOT_READY : CUDA_ERROR_OPERATING_SYSTEM;
                    send_frame(client, Operation::hello, result);
                } catch (const std::exception&) {
                    // A client may close before receiving a busy response.
                }
                continue;
            }
            if (worker.joinable()) worker.join();
            active_connection = Socket(fcntl(client.fd(), F_DUPFD_CLOEXEC, 0));
            if (!active_connection) {
                throw std::system_error(errno, std::generic_category(), "track client connection");
            }
            state = WorkerState::busy;
            worker = std::thread(serve_session, std::move(client), std::cref(driver), device,
                                 std::ref(state));
        }
    } catch (...) {
        active_connection.shutdown();
        if (worker.joinable()) worker.join();
        throw;
    }

    active_connection.shutdown();
    if (worker.joinable()) worker.join();
}

} // namespace

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--help") {
        std::cout << "Usage: kernelrelay-server [--port 48555] [--device 0]\n";
        return 0;
    }
    try {
        run(parse_options(argc, argv));
    } catch (const std::exception& error) {
        std::cerr << "KernelRelay: " << error.what() << '\n';
        return 1;
    }
}
