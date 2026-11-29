CXX ?= g++
CPPFLAGS += -I. -Iinclude
CXXFLAGS ?= -O2 -g
CXXFLAGS += -std=c++20 -Wall -Wextra -Wpedantic -fPIC -pthread
LDLIBS += -pthread

PROTOCOL = build/protocol/socket.o
CLIENT = $(addprefix build/client/,client.o context.o memory.o kernels.o errors.o)
SERVER = $(addprefix build/server/,main.o driver.o session.o memory.o kernels.o)
DEPS = $(PROTOCOL:.o=.d) $(CLIENT:.o=.d) $(SERVER:.o=.d) build/examples/benchmark.d

.PHONY: all clean
all: build/kernelrelay-server build/client/libcuda.so build/kernelrelay-benchmark

build/kernelrelay-server: $(SERVER) $(PROTOCOL)
	$(CXX) $(LDFLAGS) $^ -ldl $(LDLIBS) -o $@

build/client/libcuda.so.1: $(CLIENT) $(PROTOCOL) client/exports.map
	$(CXX) $(LDFLAGS) -shared -Wl,-soname,libcuda.so.1,-z,defs \
		-Wl,--version-script=client/exports.map $(filter %.o,$^) $(LDLIBS) -o $@

build/client/libcuda.so: build/client/libcuda.so.1
	ln -sf libcuda.so.1 $@

build/kernelrelay-benchmark: build/examples/benchmark.o build/client/libcuda.so
	$(CXX) $(LDFLAGS) $< -Lbuild/client -lcuda $(LDLIBS) -o $@

build/%.o: %.cpp
	mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -MMD -MP -c $< -o $@

clean:
	rm -rf -- build

-include $(DEPS)
