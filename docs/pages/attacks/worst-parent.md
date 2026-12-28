The malicious mote chooses the worst parent instead of the best one, for lengthening the routes.

## How It Works

**Category**: Topology | Sub-optimization

**Targeted in RPL**: the **objective function** (MRHOF), which chooses the **preferred parent** and determines the **rank**

![Schematic of the attack: worst parent](../img/attack-worst-parent.svg)

Each mote compares the possible parents by their cost up to the root, then keeps the best one. The malicious mote keeps the worst one, among those that RPL accepts. The messages that go through it thus make a detour.

The malicious mote also advertises a worse rank, as it depends on its parent. The motes below it hence end up choosing another parent, if they have one. This limits the effect, but these changes generate many DAO messages.

The attack needs a network with several hops. With only a few motes, it has nearly no effect. It can be combined with [`decreased-rank`](decreased-rank.md) for attracting more motes, but then mostly loses messages: 7 to 9% of them in the networks below, instead of 3 to 4%.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=worst-parent mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"worst-parent": {
  "rpl-mrhof.c": ["return p1_cost < p2_cost ? p1 : p2;", "return p1_cost < p2_cost ? p2 : p1;"]
}
```

The replaced code is in `best_parent`, in the objective function used by default (MRHOF). With another objective function, such as OF0, this building block has no effect.

## Effect

In two networks of 14 sensors and a malicious one, 40 meters apart from each other (a grid of 4 x 4 and a corridor of 2 x 8, with the malicious mote respectively 1 and 2 hops away from the root):

**Indicator** | **Grid without** | **Grid with** | **Corridor without** | **Corridor with**
--- | --- | --- | --- | ---
transmissions per message received by the root | 3.5 | 3.7 | 4.3 | 5.1
latency (ms) | 117 | 120 | 137 | 166
time spent transmitting | 0.13% | 0.16% | 0.13% | 0.19%
DAOs sent by the other motes | 179 | 320 | 139 | 335
messages received by the root | 100% | 97% | 100% | 96%

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

The routes are mostly lengthened in the corridor, where there are fewer ways to avoid the malicious mote.

## Detection

Show the parents that a mote uses, that is, the destinations of its DAOs:

```shell-session
$ tshark -r with-malicious/data/output.pcap \
    -Y "icmpv6.type == 155 && icmpv6.code == 2 && wpan.src64 == c1:0c:00:00:00:00:00:0f" \
    -T fields -e wpan.dst64 | sort | uniq -c
     23 c1:0c:00:00:00:00:00:02
      4 c1:0c:00:00:00:00:00:04
      8 c1:0c:00:00:00:00:00:05
```

Then compare the ranks that these parents advertise (see the [decreased rank](decreased-rank.md#detection)). In the corridor, the malicious mote (`0f`) leaves mote 2, whose lowest rank is 256, for motes 4 and 5, whose lowest ranks are 514 and 604. Without the attack, it only uses mote 2.

This is only an indication, as a legitimate mote also changes its parent when the quality of the link decreases.

## Reference

- [Implementation of Rank Attack and Its Mitigation in RPL-Based IoT Networks](https://scitepress.org/publishedPapers/2025/132051/pdf/index.html)
