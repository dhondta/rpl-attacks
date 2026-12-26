<p align="center"><img src="https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/logo.png"></p>
<h1 align="center">RPL Attacks Framework <a href="https://twitter.com/intent/tweet?text=RPL%20Attacks%20Framework%20-%20Framework%20for%20simulating%20WSN%20with%20a%20malicious%20mote%20based%20on%20Contiki%20for%20attacking%20the%20RPL%20protocol.%0D%0Ahttps%3a%2f%2fgithub%2ecom%2fdhondta%2frpl-attacks%0D%0A&hashtags=python,simulation,framework,contiki,rpl,wsn,sensors"><img src="https://img.shields.io/badge/Tweet--lightgrey?logo=twitter&style=social" alt="Tweet" height="20"/></a></h1>
<h3 align="center">Make simulations of a WSN with a malicious mote for attacking the RPL protocol.</h3>

[![Read The Docs](https://readthedocs.org/projects/rpl-attacks/badge/?version=latest)](https://rpl-attacks.readthedocs.io/en/latest/?badge=latest)
[![Build Status](https://github.com/dhondta/rpl-attacks/actions/workflows/tests.yml/badge.svg)](https://github.com/dhondta/rpl-attacks/actions/workflows/tests.yml)
[![Security](https://github.com/dhondta/rpl-attacks/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/rpl-attacks/actions/workflows/security.yml)
[![DOI](https://zenodo.org/badge/22624/dhondta/rpl-attacks.svg)](https://zenodo.org/badge/latestdoi/22624/dhondta/rpl-attacks)
[![Black Hat Arsenal Europe 2018](https://raw.githubusercontent.com/toolswatch/badges/master/arsenal/europe/2018.svg?sanitize=true)](https://www.blackhat.com/eu-18/arsenal/schedule/index.html#rpl-attacks-framework-attacking-rpl-in-wsns-12671)
[![License](https://img.shields.io/badge/license-AGPLv3-lightgrey)](https://github.com/dhondta/rpl-attacks/blob/master/LICENSE)


This project aims to provide a simple and convenient interface relying on [Contiki-NG](https://github.com/contiki-ng/contiki-ng) to generate [Cooja simulations](https://anrg.usc.edu/contiki/index.php/Cooja_Simulator) and deploy malicious motes for a [Wireless Sensor Network (WSN)](https://en.wikipedia.org/wiki/Wireless_sensor_network) that uses [Routing Protocol for Low-power and lossy devices (RPL)](https://www.ietf.org/proceedings/94/slides/slides-94-rtgarea-2.pdf) ([RFC 6550](https://tools.ietf.org/html/rfc6550)) as its network layer.

With this framework, it is possible to easily define campaign of simulations (in JSON format) either redefining RPL configuration constants, modifying single lines from the [RPL Classic library](https://github.com/contiki-ng/contiki-ng/tree/develop/os/net/routing/rpl-classic) or using an own external RPL library. Moreover, experiments in a campaign can be generated either based on a same or a randomized topology for each simulation.

See the [Wiki](https://github.com/dhondta/rpl-attacks/wiki) for additional documentation.

### A few test cases made with the framework:

#### Test case 1: flooding attack

The malicious mote has 3, 7, 10 in its range                               |  Power tracking without the malicious mote                                                |  Power tracking with the malicious mote
:-------------------------------------------------------------------------:|:-----------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------:
![The malicious mote has 3, 7, 10 in its range](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/flooding-dag.png) | ![Power tracking without the malicious mote](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/flooding-powertracking-without.png) | ![Power tracking with the malicious mote](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/flooding-powertracking-with.png)

#### Test case 2: versioning attack

Legitimate DODAG                                         |  Versioning attack in action (global repair)
:-------------------------------------------------------:|:-----------------------------------------------------:
![Legitimate DODAG](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/versioning-dag-without.png) | ![Versioning attack](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/versioning-dag-with.png)

Power tracking without the malicious mote                          |  Power tracking with the malicious mote
:-----------------------------------------------------------------:|:---------------------------------------------------------------:
![Power tracking without the malicious mote](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/versioning-powertracking-without.png) | ![Power tracking with the malicious mote](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/versioning-powertracking-with.png)

#### Test case 3a: blackhole attack

Legitimate DODAG                                               |  Blackhole attack in action
:-------------------------------------------------------------:|:-----------------------------------------------------------:
![Legitimate DODAG](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/blackhole-attack-ex1-without.png) | ![Blackhole attack](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/blackhole-attack-ex1-with.png)

#### Test case 3b: blackhole attack

Legitimate DODAG                                               |  Blackhole attack in action
:-------------------------------------------------------------:|:-----------------------------------------------------------:
![Legitimate DODAG](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/blackhole-attack-ex2-without.png) | ![Blackhole attack](https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/blackhole-attack-ex2-with.png)


## :cd: Installation

With Docker, everything is included:

 ```
 $ git clone https://github.com/dhondta/rpl-attacks.git && cd rpl-attacks
 $ make console
 ```

This builds the image the first time, then opens the console. The experiments are in `~/Experiments`. `make` lists the other shortcuts.

Without Docker, the framework requires Linux, Python 3.10 or later, [Contiki-NG](https://github.com/contiki-ng/contiki-ng), a JDK for building Cooja and the MSP430 toolchain. See the [installation page](https://rpl-attacks.readthedocs.io/en/latest/install.html) for the prerequisites.

 ```
 $ git clone https://github.com/contiki-ng/contiki-ng.git ~/contiki-ng
 $ git clone https://github.com/dhondta/rpl-attacks.git && cd rpl-attacks
 $ pip install -r requirements.txt
 $ python3 main.py setup
 ```

 > **Coming from a former version ?**
 > 
 > Contiki OS is not supported anymore and the Docker image replaces the Vagrant box, which still holds the former version of the framework.


## :sunglasses: Demonstration

This will make 3 complete examples of attacks : hello flood, version number and blackhole.

Open the console like before and type:

 ```
 user@host:rpl-attacks>> demo
 ```

Or simply launch the `demo` command from the command line:

 ```
 rpl-attacks$ make run CMD=demo         # with Docker
 rpl-attacks$ python3 main.py demo      # without Docker
 ```


## :fast_forward: Quick Start

1. Open the console (you should see something like in the following screenshot)

 ```
 rpl-attacks$ make console              # with Docker
 rpl-attacks$ python3 main.py           # without Docker
 ```
 
 <p align="center"><img src="https://github.com/dhondta/rpl-attacks/raw/master/docs/pages/img/rpl-attacks.png"></p>

2. Create a campaign of simulations

 ```
 user@host:rpl-attacks>> prepare sample-attacks
 ```

3. Go to your experiments folder (default: `~/Experiments`) and edit your new `sample-attacks.json` to suit your needs

  See [*How to create a campaign of simulations ?*](https://github.com/dhondta/rpl-attacks/blob/master/docs/pages/campaigns.md) for more information.

4. Make the simulations

 ```
 user@host:rpl-attacks>> make_all sample-attacks
 ```

5. Run the simulations (multi-processed)

 ```
 user@host:rpl-attacks>> run_all sample-attacks
 ```

  **Hint** : You can type ``status`` during ``make_all`` and ``run_all`` processing for getting the status of pending tasks.

6. Once tasks are in status ``SUCCESS`` in the status tables (visible by typing ``status``), just go to the experiment's ``results`` folders to get pictures and logs of the simulations. The related paths are the followings :

 ``[EXPERIMENTS_FOLDER]/[experiment_name]/without-malicious/results/``
 ``[EXPERIMENTS_FOLDER]/[experiment_name]/with-malicious/results/``

 
## :grimacing: Issues management

In case of bug, there should be a **crash report generated in the folder of the experiment** that the framework was processing. By convention, this is named **`crash-report-[...].txt`**. Please copy its content (without the title) in a [new Issue](https://github.com/dhondta/rpl-attacks/issues/new).
 
For contributions or suggestions, please [open an Issue](https://github.com/dhondta/rpl-attacks/issues/new) and clearly explain, using an example or a use case if appropriate.

If you want to build new RPL attacks, please refer to the [*How to make new building blocks ?*](https://github.com/dhondta/rpl-attacks/blob/master/docs/pages/building-blocks.md) section. In this case, please submit your new attack through a Pull Request.


<p align="center"><a href="#"><img src="https://img.shields.io/badge/Back%20to%20top--lightgrey?style=social" alt="Back to top" height="20"/></a></p>
