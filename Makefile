# Bare-metal build (ARM Cortex-M3 on QEMU) plus convenience targets.
# Host builds, tests, sanitizers and coverage use CMake: see CMakeLists.txt.

CROSS   ?= arm-none-eabi-
CC       = $(CROSS)gcc
OBJDUMP  = $(CROSS)objdump
SIZE     = $(CROSS)size
QEMU    ?= qemu-system-arm
BUILD   ?= build/qemu
OPT     ?= -Os

INC = -Icomponents/comm-fw/include -Icomponents/control-fw/include \
      -Icomponents/driver-if/include -Itests/hw
CPU = -mcpu=cortex-m3 -mthumb
CFLAGS = $(CPU) -std=c11 -g $(OPT) -Wall -Wextra -Werror $(INC) \
         -ffunction-sections -fdata-sections -ffile-prefix-map=$(CURDIR)=. -DACCEL_TARGET_MMIO=0x21F00000u \
         -MMD -MP
LDFLAGS = $(CPU) -nostartfiles -specs=nano.specs -specs=nosys.specs \
          -Tplatform/qemu-mps2/linker.ld -Wl,--gc-sections -Wl,-Map=$(BUILD)/hwtest.map

SRC = $(wildcard components/comm-fw/src/*.c) $(wildcard components/control-fw/src/*.c) \
      $(wildcard components/driver-if/src/*.c) \
      platform/qemu-mps2/startup.c platform/qemu-mps2/hal_qemu.c platform/qemu-mps2/main_qemu.c \
      tests/hw/hwtests.c

# make fw COV=1 BUILD=build/qemu-cov : firmware with function-entry coverage
ifeq ($(COV),1)
CFLAGS += -DACCEL_COV
SRC += platform/qemu-mps2/cov_instr.c
$(BUILD)/components/%.o: CFLAGS += -finstrument-functions
endif

OBJ = $(patsubst %.c,$(BUILD)/%.o,$(SRC))

QEMU_ARGS = -M mps2-an385 -cpu cortex-m3 -nographic -semihosting-config enable=on,target=native

.PHONY: fw qemu-run size clean

# header changes must rebuild objects: -MMD writes .d files, include them
-include $(OBJ:.o=.d)

fw: $(BUILD)/hwtest.elf

$(BUILD)/%.o: %.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/hwtest.elf: $(OBJ)
	$(CC) $(OBJ) $(LDFLAGS) -o $@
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
