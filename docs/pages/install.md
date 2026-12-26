This section explains how to install the framework and how to tune its configuration.

-----

## System & Software Requirements

The framework runs on Linux with **Python 3.10 or later** and relies on [**Contiki-NG**](https://github.com/contiki-ng/contiki-ng), which is used as is: neither Contiki-NG nor its simulator, Cooja, is modified.

The following software products are prerequisites:

- [Contiki-NG](https://github.com/contiki-ng/contiki-ng), including its `tools/cooja` submodule
- A Java Development Kit, in the version that Cooja requires (JDK 25 at the time of writing ; see `javaVersion` in `tools/cooja/build.gradle`)
- The GCC compiler for MSP430 microcontrollers, version 4.7.4 (the one that [Contiki-NG uses](https://github.com/contiki-ng/contiki-ng/blob/develop/tools/docker/Dockerfile))
- GNU Make and Git
- TShark, for converting the network captures to CSV (optional)

!!! warning "Migrating from Contiki OS"
    
    Former versions of the framework relied on [Contiki OS](https://github.com/contiki-os/contiki), which is not supported anymore. If you have a `~/.rpl-attacks.conf` file, set its `contiki_folder` to the folder of Contiki-NG. Experiments made with a former version must be made again, and custom building blocks must be checked against the [source code of RPL Classic](building-blocks.md#basics).

!!! warning "Vagrant box"
    
    The [Vagrant box](https://app.vagrantup.com/dhondta/boxes/rpl-attacks) still holds the former version of the framework, with Contiki OS.

-----

## Installation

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

