# Bare-metal firmware for QEMU, plus convenience targets.
# Host builds, tests, sanitizers and coverage use CMake: see CMakeLists.txt.
#
#   make fw                                 Cortex-M3 with GCC (the default)
#   make fw TARGET=riscv TOOLCHAIN=clang    RV32IMAC with Clang and LLD
#   make qemu-run TARGET=riscv              build it and boot it

TARGET    ?= arm
TOOLCHAIN ?= gcc
OPT       ?= -Os
# one folder per combination, so objects of two CPUs never mix
BUILD     ?= build/qemu$(if $(filter arm-gcc,$(TARGET)-$(TOOLCHAIN)),,-$(TARGET)-$(TOOLCHAIN))

ifeq ($(TARGET),arm)
CROSS  ?= arm-none-eabi-
ARCH    = -mcpu=cortex-m3 -mthumb
TRIPLE  = thumbv7m-none-eabi
BOARD   = qemu-mps2
NAME    = mps2-an385 (Cortex-M3)
MMIO    = 0x21F00000u
else ifeq ($(TARGET),riscv)
CROSS  ?= riscv64-unknown-elf-
ARCH    = -march=rv32imac_zicsr -mabi=ilp32
TRIPLE  = riscv32-unknown-elf
BOARD   = qemu-virt-rv32
NAME    = virt (RV32IMAC)
MMIO    = 0x81F00000u
# Ubuntu's newlib is for ARM only, so this target brings the few functions it needs
LIBC    = platform/common/libc
else
$(error TARGET is "$(TARGET)", use arm or riscv)
endif

ifeq ($(TOOLCHAIN),gcc)
CC      = $(CROSS)gcc $(ARCH)
SIZE    = $(CROSS)size
LIBS    = $(if $(LIBC),-nostdlib -lgcc,-nostartfiles -specs=nano.specs -specs=nosys.specs)
# without this GCC turns the loop inside memset() into a call to memset()
$(BUILD)/platform/common/libc/libc.o: CFLAGS += -fno-tree-loop-distribute-patterns
else ifeq ($(TOOLCHAIN),clang)
CC      = clang --target=$(TRIPLE) $(ARCH)
SIZE    = llvm-size
# Clang and LLD do the work, the C library and libgcc come from the GCC package
gcc_lib = $(shell $(CROSS)gcc $(ARCH) -print-file-name=$(1))
LIBS    = -fuse-ld=lld -nostdlib $(if $(LIBC),,$(call gcc_lib,libc_nano.a) $(call gcc_lib,libnosys.a)) $(call gcc_lib,libgcc.a)
SYSINC  = $(if $(LIBC),,-isystem $(NEWLIB_INC))
NEWLIB_INC ?= /usr/include/newlib
else
$(error TOOLCHAIN is "$(TOOLCHAIN)", use gcc or clang)
endif

INC = -Icomponents/comm-fw/include -Icomponents/control-fw/include \
      -Icomponents/driver-if/include -Itests/hw
CFLAGS = -std=c11 -g $(OPT) -Wall -Wextra -Werror $(INC) \
         -ffunction-sections -fdata-sections -ffile-prefix-map=$(CURDIR)=. \
         -DACCEL_TARGET_MMIO=$(MMIO) '-DACCEL_BOARD="$(NAME)"' \
         $(if $(LIBC),-ffreestanding -isystem $(LIBC),$(SYSINC)) \
         -MMD -MP
LDFLAGS = -Tplatform/$(BOARD)/linker.ld -Wl,--gc-sections -Wl,-Map=$(BUILD)/hwtest.map

SRC = $(wildcard components/comm-fw/src/*.c) $(wildcard components/control-fw/src/*.c) \
      $(wildcard components/driver-if/src/*.c) \
      platform/$(BOARD)/startup.c platform/$(BOARD)/hal_qemu.c \
      platform/common/hal_print.c platform/common/main_qemu.c \
      $(if $(LIBC),$(LIBC)/libc.c) \
      tests/hw/hwtests.c

# make fw COV=1 BUILD=build/qemu-cov : firmware with function-entry coverage
ifeq ($(COV),1)
CFLAGS += -DACCEL_COV
SRC += platform/common/cov_instr.c
$(BUILD)/components/%.o: CFLAGS += -finstrument-functions
endif

OBJ = $(patsubst %.c,$(BUILD)/%.o,$(SRC))

.PHONY: fw qemu-run size clean

# header changes must rebuild objects: -MMD writes .d files, include them
-include $(OBJ:.o=.d)

fw: $(BUILD)/hwtest.elf

$(BUILD)/%.o: %.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/hwtest.elf: $(OBJ)
	$(CC) $(OBJ) $(LDFLAGS) $(LIBS) -o $@
	$(SIZE) $@

qemu-run: $(BUILD)/hwtest.elf
	python3 tools/qemu_run.py $(BUILD)/hwtest.elf

size: $(BUILD)/hwtest.elf
	$(SIZE) $<

clean:
	rm -rf build

# ---- Docker dev environment (works the same on Linux and Apple Silicon) ----
IMAGE ?= aiafl:dev
.PHONY: docker-build docker-shell docker-test
docker-build:
	docker build -t $(IMAGE) .
docker-shell: docker-build
	docker run --rm -it --user "$$(id -u):$$(id -g)" -e HOME=/tmp -v "$(CURDIR)":/work $(IMAGE) bash
docker-test: docker-build
	docker run --rm --user "$$(id -u):$$(id -g)" -e HOME=/tmp -v "$(CURDIR)":/work $(IMAGE) tools/lanes.sh all

# ---- known-good SDK integration (tools/integrate.py), runs in the container ----
DOCKER_RUN = docker run --rm --user "$$(id -u):$$(id -g)" -e HOME=/tmp -v "$(CURDIR)":/work $(IMAGE)
.PHONY: integrate integrate-demo integrate-repro
integrate: docker-build
	$(DOCKER_RUN) python3 tools/integrate.py run
integrate-demo: docker-build
	$(DOCKER_RUN) python3 tools/integrate.py demo
integrate-repro: docker-build
	$(DOCKER_RUN) python3 tools/integrate.py repro
