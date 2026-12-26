This section explains how to install the framework and how to tune its configuration.

-----

## Docker

The Docker image includes the framework, Contiki-NG, Cooja and the compiler. It is made for x86-64.

```shell-session
$ git clone https://github.com/dhondta/rpl-attacks.git && cd rpl-attacks
rpl-attacks$ make console
```

This builds the image the first time, then opens the console. The `Makefile` provides these shortcuts, and uses `sudo` if your user cannot access Docker:

Command | Description
--- | ---
`make` | list the shortcuts and their variables
`make build` | build the image, or update it after a change
`make console` | open the console
`make gui` | open the console with access to the display, for Cooja's window (Linux host with X11 or XWayland)
`make run CMD="run my-simulation"` | run a single command of the framework
`make test` | run the tests
`make clean` | remove the image ; the experiments are kept

Set `EXPERIMENTS` to use another folder than `~/Experiments`, e.g. `make console EXPERIMENTS=/data/experiments`, and `DEVICE` to give access to a plugged mote, e.g. `make run CMD="build my-simulation" DEVICE=/dev/ttyUSB0`.

**Update** the framework with `git pull`, then `make build` ; the `update` command does not apply to the image. Contiki-NG is set to a commit that the framework is tested with ; use another one with `make build CONTIKI_NG_REF=[commit]`.

### Without the Makefile

```shell-session
rpl-attacks$ docker build -t rpl-attacks .
rpl-attacks$ mkdir -p ~/Experiments
rpl-attacks$ docker run --rm -it -v ~/Experiments:/home/user/Experiments rpl-attacks
```

The experiments are in `~/Experiments` on the host and belong to the owner of this folder. Create it before the first run, otherwise Docker creates it as root.

**Run a single command**, e.g. the tests:

```shell-session
$ docker run --rm rpl-attacks test
```

**Open Cooja's window** with the `cooja` command (Linux host with X11 or XWayland):

```shell-session
$ xhost +si:localuser:$(whoami)
$ docker run --rm -it --ipc=host -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
    -v ~/Experiments:/home/user/Experiments rpl-attacks cooja my-simulation
```

**Upload the malicious mote** to a plugged device with the `build` command:

```shell-session
$ docker run --rm -it --device /dev/ttyUSB0 -v ~/Experiments:/home/user/Experiments rpl-attacks build my-simulation
```

**Use another commit of Contiki-NG** with `docker build --build-arg CONTIKI_NG_REF=[commit] -t rpl-attacks .`.

-----

## Installation without Docker

### Requirements

The framework runs on Linux with **Python 3.10 or later** and relies on [**Contiki-NG**](https://github.com/contiki-ng/contiki-ng), which is used as is: neither Contiki-NG nor its simulator, Cooja, is modified.

The following software products are prerequisites:

- [Contiki-NG](https://github.com/contiki-ng/contiki-ng), including its `tools/cooja` submodule
- A Java Development Kit, in the version that Cooja requires (JDK 25 at the time of writing ; see `javaVersion` in `tools/cooja/build.gradle`)
- The GCC compiler for MSP430 microcontrollers, version 4.7.4 (the one that [Contiki-NG uses](https://github.com/contiki-ng/contiki-ng/blob/develop/tools/docker/Dockerfile))
- GNU Make and Git
- TShark, for converting the network captures to CSV (optional)

!!! warning "Migrating from Contiki OS"
    
    Former versions of the framework relied on [Contiki OS](https://github.com/contiki-os/contiki), which is not supported anymore. This includes the Vagrant box, which the Docker image replaces. If you have a `~/.rpl-attacks.conf` file, set its `contiki_folder` to the folder of Contiki-NG. Experiments made with a former version must be made again, and custom building blocks must be checked against the [source code of RPL Classic](building-blocks.md#basics).

### Steps

**1. Clone the repositories**

```shell-session
$ git clone https://github.com/dhondta/rpl-attacks.git
$ git clone https://github.com/contiki-ng/contiki-ng.git ~/contiki-ng
$ cd ~/contiki-ng && git submodule update --init tools/cooja
```

!!! tip "Behind a proxy ?"
    
    Setting: `git config --global http.proxy http://[user]:[pwd]@[host]:[port]`
    
    Unsetting: `git config --global --unset http.proxy`
    
    Getting: `git config --global --get http.proxy`

**2. Install prerequisite software**

```shell-session
$ sudo apt-get install build-essential git python3-venv tshark
$ wget https://github.com/pjonsson/msp430gcc-binary/releases/download/v1.1/mspgcc-4.7.4-linux-x86_64.tar.bz2
$ sudo tar xf mspgcc-4.7.4-linux-x86_64.tar.bz2 -C /usr/local --strip-components=1
```

For the JDK, use the package of your distribution if it provides the right version, or e.g. [Eclipse Temurin](https://adoptium.net/temurin/releases/). Check that `java -version` displays it.

**3. Install Python requirements**

```shell-session
$ cd rpl-attacks
rpl-attacks$ python3 -m venv venv && source venv/bin/activate
rpl-attacks$ pip install -r requirements.txt
```

**4. Setup and test the framework**

The setup builds Cooja and creates desktop shortcuts.

```shell-session
rpl-attacks$ python3 main.py setup
rpl-attacks$ python3 main.py test
```

-----

## Non-Standard Configuration

**This section only applies if you want to tune Contiki-NG's source folder and/or your experiments folder.**

Create a default configuration file

```shell-session
rpl-attacks$ python3 main.py config
```

or create a configuration file with your own parameters (respectively, *contiki_folder* and *experiments_folder*)

```shell-session
rpl-attacks$ python3 main.py config /opt/contiki-ng ~/simulations
```

Parameters :

- `contiki_folder`: the path to your Contiki-NG installation

>  [default: `~/contiki-ng`]

- `experiments_folder`: the path to your experiments folder

>  [default: `~/Experiments`]

These parameters can be later tuned by editing ``~/.rpl-attacks.conf``. These are written in a section named "RPL Attacks Framework Configuration".

Example configuration file :

```cfg
[RPL Attacks Framework Configuration]
contiki_folder = /opt/contiki-ng
experiments_folder = ~/simulations
```

