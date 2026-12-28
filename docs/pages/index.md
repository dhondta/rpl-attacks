[![Security](https://github.com/dhondta/rpl-attacks/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/rpl-attacks/actions/workflows/security.yml)

RPL Attacks Framework simulates attacks against [RPL](https://tools.ietf.org/html/rfc6550), the routing protocol of many low-power wireless networks. It builds malicious motes from a few lines of JSON, runs the Wireless Sensor Network (WSN) with and without them in Cooja, the simulator of [Contiki-NG](https://github.com/contiki-ng/contiki-ng), and gives a PDF report comparing both.

![RPL Attacks Framework console](img/rpl-attacks.png)

-----

## Where to Start

I want to... | See
--- | ---
install the framework | [Installation](install.md)
run a first attack | [Usage](usage.md)
compare several attacks, or use my own motes | [Campaigns](campaigns.md)
know how the attacks work | [Attacks](attacks/index.md)
make a new attack | [Tutorial](tutorial.md), then [Building Blocks](building-blocks.md)
understand the results | [Reporting](report.md)
look up a command or an option | [Commands](commands.md)
solve a problem | [Troubleshooting](troubleshooting.md)

-----

## Vocabulary

- **Mote**: a node of the network. The **root** collects the messages of the **sensors** ; **malicious** motes perform the attack.
- **DODAG** (Destination Oriented Directed Acyclic Graph): the routes built by RPL. Each mote chooses a parent for reaching the root.
- **Rank**: the position of a mote in the DODAG, which increases with the distance from the root.
- **DIO**, **DIS** and **DAO**: the messages of RPL, respectively for advertising the DODAG, asking for DIO's and advertising the routes towards the motes.
- **Building block**: a modification of RPL that makes an attack.
- **Experiment**: a network simulated without, then with the malicious motes.
- **Campaign**: a set of experiments described in a JSON file.

-----

## Test Cases

These pictures come from simulations of 120 seconds with 10 sensors, mote 0 being the root. The networks are generated at random, so your results will be different. These attacks, with a single malicious mote, are in the campaign of the [`demo`](commands.md#campaign) command (`examples/rpl-attacks.json`).

**Hello flood**

The malicious mote (11) keeps asking its neighbors for routing information. The legitimate motes spend 6 times as long receiving messages. Beware of the different scales.

Without the attack | With the attack
:---:|:---:
![Radio activity without the flood](img/demo-flooding-without.png) | ![Radio activity with the flood](img/demo-flooding-with.png)

**Version number**

The malicious mote increases the version of the DODAG, forcing the network to rebuild it (global repair). The legitimate motes spend 4 times as long transmitting and 5 times as long receiving.

Without the attack | With the attack
:---:|:---:
![Radio activity without the version attack](img/demo-versioning-without.png) | ![Radio activity with the version attack](img/demo-versioning-with.png)

**Blackhole**

The malicious mote (in red) advertises the rank of the root, then drops the messages that it attracted. Motes 4, 7 and 9 choose it as their parent: the root receives 52 of 67 messages, instead of all of them.

DODAG | Impact on the application
:---:|:---:
![DODAG with the blackhole](img/demo-blackhole-dodag-with.png) | ![Delivery ratio and latency with the blackhole](img/demo-blackhole-application-with.png)

**Several malicious motes**

Three motes flood the network at the same time. The root receives 61 of 67 application messages, instead of 65 of 66 without the attack.

DODAG | Impact on the application
:---:|:---:
![DODAG with three malicious motes](img/demo-multiple-dodag.png) | ![Delivery ratio and latency with three malicious motes](img/demo-multiple-application.png)

-----

## Literature

This framework started as an academic project in 2016, in the scope of a course on *Mobile and Embedded Devices*.

- [Academic report](report.pdf)
- [Black Hat Arsenal Europe 2018 presentation](bheu18-arsenal-presentation.pdf)

These documents describe former versions, which relied on Contiki OS.
