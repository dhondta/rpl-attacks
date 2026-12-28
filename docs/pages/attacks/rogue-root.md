The malicious mote creates its own DODAG, that the other motes join instead of the real one.

## How It Works

**Category**: Traffic | Misappropriation (identity)

**Targeted in RPL**: the **DODAG ID** in the DIO messages, from which the motes choose their **DODAG** and their **preferred parent**

![Schematic of the attack: rogue root](../img/attack-rogue-root.svg)

A DODAG is identified by the address of its root, the DODAG ID, that each DIO contains. A mote that receives the DIOs of several DODAGs chooses one of them, mostly according to its rank in each.

The malicious mote acts as a root: it advertises its own DODAG, with the rank of a root. Nothing allows the motes to know which root is the real one. Those that join the wrong DODAG send their messages to the malicious mote.

This attack does not need any building block, but another [type of malicious mote](../commands.md#options-of-make):

```shell-session
user@host:rpl-attacks>> make my-simulation mtype_malicious=root mtype_root=echo mtype_sensor=echo
```

In a [campaign](../campaigns.md#malicious), use `"type": "root"` in the **malicious** section.

## Effect

The table shows the ratio of the messages that the real root receives, in two networks of 14 sensors and a malicious one, 40 meters apart from each other. In the grid (4 x 4), the malicious mote is next to the corner of the root. In the corridor (2 x 8), it is 2 hops away from the root.

**Network** | **Without the attack** | **With the rogue root**
--- | --- | ---
grid | 100% | 0%
corridor | 100% | 17%

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

This is the most harmful attack of the framework in these networks. It is favored by their layout, as the real root is in a corner while the malicious mote is closer to the center. In a smaller network, where most motes are close to the real root, the effect can be much lower.

## Detection

List the DODAGs and count the motes that advertise each of them:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 1" \
    -T fields -e icmpv6.rpl.dio.dagid -e wpan.src64 | sort -u | cut -f1 | uniq -c
      2 fd00::c30c:0:0:0
     14 fd00::c30c:0:0:f
```

There should be a single DODAG, whose ID is the address of the real root.

## Reference

- [RFC 7416, section 6.3.2](https://datatracker.ietf.org/doc/html/rfc7416#section-6.3.2): node identity misappropriation
