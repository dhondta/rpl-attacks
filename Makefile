# Shortcuts for building and running the Docker image ; 'make' lists them

IMAGE       ?= rpl-attacks
EXPERIMENTS ?= $(HOME)/Experiments
# use sudo only if the user cannot access Docker
DOCKER      ?= $(shell docker info >/dev/null 2>&1 && echo docker || echo sudo docker)

BUILD_ARGS   = $(foreach arg,PYTHON_VERSION CONTIKI_NG_REF,$(if $($(arg)),--build-arg $(arg)=$($(arg))))
# allocate a terminal only if there is one, so that commands can also be piped or run from a script
RUN          = $(DOCKER) run --rm -i $$([ -t 0 ] && echo -t) -v "$(EXPERIMENTS):/home/user/Experiments" \
                 $(if $(DEVICE),--device "$(DEVICE)")
DISPLAY_ARGS = --ipc=host -e DISPLAY="$$DISPLAY" -v /tmp/.X11-unix:/tmp/.X11-unix

.DEFAULT_GOAL := help
.PHONY: help build console gui run test clean prepare

help:  ## show this help
	@echo "Usage: make [target] [VARIABLE=value ...]"
	@echo
	@echo "Targets:"
	@sed -n 's/^\([a-z]*\):.*  ## \(.*\)/  \1|\2/p' $(firstword $(MAKEFILE_LIST)) | awk -F'|' '{printf "%-14s%s\n", $$1, $$2}'
	@echo
	@echo "Variables:"
	@echo "  CMD             command of the framework, e.g. CMD=\"run my-simulation\" (run, gui)"
	@echo "  DEVICE          plugged mote to give access to, e.g. /dev/ttyUSB0 (console, gui, run)"
	@echo "  EXPERIMENTS     folder of the experiments (default: ~/Experiments)"
	@echo "  IMAGE           name of the image (default: rpl-attacks)"
	@echo "  DOCKER          Docker command (default: docker, with sudo if needed)"
	@echo "  PYTHON_VERSION  version of Python in the image (build)"
	@echo "  CONTIKI_NG_REF  commit of Contiki-NG in the image (build)"

build:  ## build the image, or update it after a change
	$(DOCKER) build $(BUILD_ARGS) -t $(IMAGE) .

console: prepare  ## open the console
	$(RUN) $(IMAGE)

gui: prepare  ## open the console, or run CMD, with access to the display (for Cooja's window)
	xhost +si:localuser:$$(id -un)
	$(RUN) $(DISPLAY_ARGS) $(IMAGE) $(CMD)

run: prepare  ## run a single command of the framework, given with CMD
	$(if $(CMD),,$(error CMD is missing, e.g. make run CMD="run my-simulation"))$(RUN) $(IMAGE) $(CMD)

test: prepare  ## run the tests of the framework
	$(DOCKER) run --rm $(IMAGE) test

clean:  ## remove the image ; the experiments are kept
	$(DOCKER) image rm $(IMAGE)

# build the image if it does not exist yet and create the folder of experiments, otherwise Docker creates it as root
prepare:
	@mkdir -p "$(EXPERIMENTS)"
	@$(DOCKER) image inspect $(IMAGE) >/dev/null 2>&1 || $(MAKE) --no-print-directory build
