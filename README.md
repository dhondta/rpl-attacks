<p align="center" id="top"><img src="docs/pages/img/logo.png" alt="RPL Attacks Framework"></p>
<h1 align="center">RPL Attacks Framework <a href="https://twitter.com/intent/tweet?text=RPL%20Attacks%20Framework%20-%20Framework%20for%20simulating%20WSN%20with%20malicious%20motes%20based%20on%20Contiki-NG%20for%20attacking%20the%20RPL%20protocol.%0D%0Ahttps%3a%2f%2fgithub%2ecom%2fdhondta%2frpl-attacks%0D%0A&hashtags=python,simulation,framework,contiki,rpl,wsn,sensors"><img src="https://img.shields.io/badge/Tweet--lightgrey?logo=twitter&style=social" alt="Tweet" height="20"/></a></h1>
<h3 align="center">Simulate attacks against the RPL routing protocol and measure their impact on a wireless sensor network.</h3>

[![Read The Docs](https://readthedocs.org/projects/rpl-attacks/badge/?version=latest)](https://rpl-attacks.readthedocs.io/en/latest/?badge=latest)
[![Build Status](https://github.com/dhondta/rpl-attacks/actions/workflows/tests.yml/badge.svg)](https://github.com/dhondta/rpl-attacks/actions/workflows/tests.yml)
[![Security](https://github.com/dhondta/rpl-attacks/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/rpl-attacks/actions/workflows/security.yml)
[![DOI](https://zenodo.org/badge/22624/dhondta/rpl-attacks.svg)](https://doi.org/10.5281/zenodo.1694632)
[![Black Hat Arsenal Europe 2018](https://img.shields.io/badge/Black%20Hat%20Arsenal-Europe%202018-black)](https://www.blackhat.com/eu-18/arsenal/schedule/index.html#rpl-attacks-framework-attacking-rpl-in-wsns-12671)
[![License](https://img.shields.io/badge/license-AGPLv3-lightgrey)](https://github.com/dhondta/rpl-attacks/blob/main/LICENSE)

[RPL](https://tools.ietf.org/html/rfc6550) is the routing protocol of many low-power wireless networks. This framework builds malicious motes from a few lines of JSON, runs the network **with and without** them in the [Cooja](https://github.com/contiki-ng/cooja) simulator of [Contiki-NG](https://github.com/contiki-ng/contiki-ng), and gives a PDF report comparing both.

<p align="center"><img src="docs/pages/img/rpl-attacks.png" alt="Console of RPL Attacks Framework" width="850"></p>


## :fast_forward: Quick Start

You only need [Docker](https://docs.docker.com/engine/install/) on an x86-64 Linux host, Git and Make:

```sh
$ git clone https://github.com/dhondta/rpl-attacks.git && cd rpl-attacks
$ make console
```

This builds the image the first time, then opens the console. Make your first attack, and run it when it is ready:

```
user@host:rpl-attacks>> make my-simulation blocks=hello-flood duration=120
user@host:rpl-attacks>> run my-simulation
```

Then open `~/Experiments/my-simulation/report.pdf`. That's it!

> `TAB` completes commands, options and values, `status` shows the running tasks and `make` (outside of the console) lists the other shortcuts. For installing without Docker, see the [documentation](https://rpl-attacks.readthedocs.io/en/latest/install.html).


## :sparkles: Features

- :jigsaw: **Attacks as building blocks**: set constants of RPL or replace lines of its source code from a JSON file, or bring your own RPL library
- :imp: **One or several malicious motes** in networks generated with a random or common topology
- :bar_chart: **Automatic results**: DODAG and its evolution, radio activity, CPU time, delivery ratio, latency, packet capture and PDF report
- :rocket: **Campaigns** of simulations, run in parallel in background
- :satellite: **Your own applications** as motes, and the malicious one can be uploaded to a real device
- :whale: **Everything in a Docker image**: Contiki-NG, Cooja and the compiler


## :mag: How It Works

```mermaid
flowchart LR
    A[Campaign<br/>JSON] --> C{{make}}
    B[Building<br/>blocks] --> C
    C --> D[Network<br/>without attack]
    C --> E[Network<br/>with attack]
    D --> F{{run}}
    E --> F
    F --> G[Charts, CSV,<br/>PCAP]
    G --> H[PDF<br/>report]
```


## :boom: Attacks in Action

These pictures come from simulations of 120 seconds with 10 Z1 sensors, the root being mote 0. The networks are generated at random, so your results will be different.

### Hello flood

The malicious mote (11) keeps asking its neighbors for routing information. The legitimate motes spend **6 times as long receiving** messages. Beware of the different scales.

Without the attack | With the attack
:---:|:---:
![Radio activity without the flood](docs/pages/img/demo-flooding-without.png) | ![Radio activity with the flood](docs/pages/img/demo-flooding-with.png)

### Version number

The malicious mote increases the version of the DODAG, forcing the network to rebuild it again and again. The legitimate motes spend **4 times as long transmitting** and **5 times as long receiving**.

Without the attack | With the attack
:---:|:---:
![Radio activity without the version attack](docs/pages/img/demo-versioning-without.png) | ![Radio activity with the version attack](docs/pages/img/demo-versioning-with.png)

### Blackhole

The malicious mote (in red) advertises the rank of the root, then drops the messages that it attracted. Motes 4, 7 and 9 choose it as their parent: the root receives **52 of 67** messages, instead of all of them.

DODAG | Impact on the application
:---:|:---:
![DODAG with the blackhole](docs/pages/img/demo-blackhole-dodag-with.png) | ![Delivery ratio and latency with the blackhole](docs/pages/img/demo-blackhole-application-with.png)

### Several malicious motes

Three motes flood the network at the same time. The application starts losing messages: the root receives **61 of 67**, instead of 65 of 66 without the attack.

DODAG | Impact on the application
:---:|:---:
![DODAG with three malicious motes](docs/pages/img/demo-multiple-dodag.png) | ![Delivery ratio and latency with three malicious motes](docs/pages/img/demo-multiple-application.png)

The demonstration campaign runs the [seventeen attacks](https://rpl-attacks.readthedocs.io/en/latest/attacks/index.html) of the framework. In the console:

```
user@host:rpl-attacks>> demo
```


## :test_tube: Make Your Own

**A campaign** compares several attacks on the same network. Create one with `prepare my-campaign`, edit `~/Experiments/my-campaign.json`, then use `make_all my-campaign` and `run_all my-campaign`:

```json
{
  "BASE": {
    "simulation": {"number-motes": 10, "duration": 120, "root": "echo", "sensor": "echo"}
  },
  "one-flooder": {
    "malicious": {"building-blocks": ["hello-flood"]}
  },
  "three-flooders": {
    "malicious": {"building-blocks": ["hello-flood"], "number-malicious-motes": 3}
  }
}
```

**A building block** is an entry of [`templates/building-blocks.json`](templates/building-blocks.json). This is the whole version number attack:

```json
"increased-version": {
  "rpl-icmp6.c": ["dag->version;", "dag->version++;"]
}
```

With Docker, use `make build` after changing the building blocks or adding a mote.


## :books: Documentation

| | |
|---|---|
| [Installation](https://rpl-attacks.readthedocs.io/en/latest/install.html) | With and without Docker |
| [Usage](https://rpl-attacks.readthedocs.io/en/latest/usage.html) and [commands](https://rpl-attacks.readthedocs.io/en/latest/commands.html) | From the console, the command line or a script |
| [Tutorial](https://rpl-attacks.readthedocs.io/en/latest/tutorial.html) | Make an attack from scratch, with the blackhole as an example |
| [Attacks](https://rpl-attacks.readthedocs.io/en/latest/attacks/index.html) | How each attack works, its effect and how to detect it |
| [Campaigns](https://rpl-attacks.readthedocs.io/en/latest/campaigns.html) | All the parameters, and how to use your own motes |
| [Building blocks](https://rpl-attacks.readthedocs.io/en/latest/building-blocks.html) | How to design a new attack |
| [Reporting](https://rpl-attacks.readthedocs.io/en/latest/report.html) | How to tune the reports |
| [Troubleshooting](https://rpl-attacks.readthedocs.io/en/latest/troubleshooting.html) | Common problems and questions |

The project started as academic work in 2016 (see the [report](https://rpl-attacks.readthedocs.io/en/latest/report.pdf)) and was presented at [Black Hat Arsenal Europe 2018](https://rpl-attacks.readthedocs.io/en/latest/bheu18-arsenal-presentation.pdf).

> **Coming from a former version?** Contiki-NG replaces Contiki OS and the Docker image replaces the Vagrant box. Experiments must be made again.


## :handshake: Contributing

New attacks are welcome as Pull Requests! See the [contributing page](https://rpl-attacks.readthedocs.io/en/latest/contributing.html).

For a bug or a suggestion, please [open an issue](https://github.com/dhondta/rpl-attacks/issues/new). If the framework crashed, copy the content of the `crash-report-[...].txt` file of your experiment. For a vulnerability, follow the [security policy](SECURITY.md) instead.

Please also read the [disclaimer](DISCLAIMER.md).


<p align="center"><a href="#top"><img src="https://img.shields.io/badge/Back%20to%20top--lightgrey?style=social" alt="Back to top" height="20"/></a></p>
