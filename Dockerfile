# syntax=docker/dockerfile:1.7
# Targets:
#   dev        (default) toolchain image for building, testing and the learning modules. Runs as a non-root user.
#   firmware   scratch image holding only hwtest.elf:  docker build --target firmware --output type=local,dest=out .
#   dashboard  distroless, non-root image serving the build page (Django + gunicorn)
# Base images are pinned by digest. Update them on purpose, not by accident.
ARG UBUNTU=ubuntu:24.04@sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18
ARG PYSLIM=python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
ARG DISTROLESS=gcr.io/distroless/python3-debian12:nonroot@sha256:7d1042ce588ab97019fe95c24ffca7bc5a82ccdac572511d5e09bda4435c89c5

# ---- toolchain: everything needed to build and test, nothing else ----
FROM ${UBUNTU} AS toolchain
ENV DEBIAN_FRONTEND=noninteractive
# Packages are not version-pinned: the base image is pinned by digest, and pinned apt versions disappear from the mirror.
# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential clang clang-tidy clang-format llvm lld libclang-rt-18-dev cmake ninja-build make \
        gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi \
        gcc-riscv64-unknown-elf qemu-system-arm qemu-system-misc gdb gdb-multiarch cppcheck gcovr \
        libcmocka-dev libgtest-dev python3 python3-pytest python3-django git file valgrind ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/usr/lib/llvm-18/bin:${PATH}"
# git refuses to touch a bind-mounted repo owned by another uid. CI users differ, so trust any path.
RUN git config --system --add safe.directory '*' \
    && git config --system user.name "dev" && git config --system user.email "dev@example.com"

# ---- firmware-build: compile the QEMU firmware image from a clean copy of the sources ----
FROM toolchain AS firmware-build
WORKDIR /src
COPY Makefile ./
COPY components components
COPY platform platform
COPY tests/hw tests/hw
RUN make -s fw BUILD=/out

# ---- firmware: just the ELF, no OS ----
FROM scratch AS firmware
COPY --from=firmware-build /out/hwtest.elf /hwtest.elf

# ---- dashboard-deps: pure-python wheels installed into one folder, in the same Python as distroless ----
FROM ${PYSLIM} AS dashboard-deps
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN pip install --target /deps "Django>=4.2,<5.0" "gunicorn>=22,<24" && mkdir /data

# ---- dashboard: distroless, non-root (uid 65532), no shell, no package manager ----
FROM ${DISTROLESS} AS dashboard
LABEL org.opencontainers.image.source="https://github.com/gerardrecinto/ai-accelerator-firmware-library" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="ai-accelerator-firmware-library build page"
ENV PYTHONPATH=/deps:/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DASH_DB=/data/db.sqlite3 DASH_HOSTS=localhost,127.0.0.1
COPY --from=dashboard-deps /deps /deps
COPY --from=dashboard-deps --chown=65532:65532 /data /data
COPY --chown=65532:65532 dashboard /app
WORKDIR /app
USER 65532:65532
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["/usr/bin/python3", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/sdks/', timeout=2)"]
ENTRYPOINT ["/usr/bin/python3", "/app/entrypoint.py"]

# ---- dev: the default target. Non-root. ----
FROM toolchain AS dev
LABEL org.opencontainers.image.source="https://github.com/gerardrecinto/ai-accelerator-firmware-library" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.title="ai-accelerator-firmware-library dev"
# the ubuntu user (uid 1000) ships with the base image. Pass --user "$(id -u):$(id -g)" to match your files.
USER 1000:1000
ENV HOME=/home/ubuntu
WORKDIR /work
CMD ["bash"]
