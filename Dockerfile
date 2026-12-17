FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential clang clang-tidy clang-format llvm lld cmake ninja-build make \
    gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi \
    qemu-system-arm gdb gdb-multiarch cppcheck gcovr \
    libcmocka-dev libgtest-dev python3 python3-pytest git file valgrind ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/usr/lib/llvm-18/bin:${PATH}"
RUN git config --system --add safe.directory '*' \
    && git config --system user.name "lab" && git config --system user.email "lab@example.com"
WORKDIR /work
RUN apt-get update && apt-get install -y --no-install-recommends libclang-rt-18-dev && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends python3-django && rm -rf /var/lib/apt/lists/*
