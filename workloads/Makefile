NVCC ?= nvcc
OUTPUT ?= ../build/workloads/npp-image

.PHONY: all
all: $(OUTPUT)

$(OUTPUT): npp_image.cpp image_file.hpp npp_context.hpp
	mkdir -p $(dir $@)
	$(NVCC) -std=c++17 --cudart shared $< -lnppif -lnppig -lnppc -o $@
