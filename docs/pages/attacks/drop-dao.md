The malicious mote does not forward the routes of the motes below it, so these motes do not receive the messages from the root anymore.

## How It Works

**Category**: Topology | Isolation

**Targeted in RPL**: the **DAO** messages, from which the ancestors build their **routing tables**

![Schematic of the attack: DAO dropping](../img/attack-drop-dao.svg)

Each mote advertises its route in DAO messages, sent to its parent. With RPL Classic, each parent stores the route, then forwards the DAO up to the root.

The malicious mote stores the routes but does not forward the DAOs. The motes above it, including the root, thus have no route to the motes below it. Their messages to the root still arrive, as these only need a parent.

This is the counterpart of the [blackhole](blackhole.md) for the other direction. It does not need any additional traffic: the malicious mote even sends fewer messages.

In the published attack, the malicious mote also sends a fake acknowledgment to the victim. This is not needed here, as Contiki-NG does not request any acknowledgment by default (`RPL_CONF_WITH_DAO_ACK`).

For affecting more motes, the attack can be combined with [`decreased-rank`](decreased-rank.md):

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,drop-dao mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"drop-dao": {
  "rpl-icmp6.c": ["LOG_DBG(\"Forwarding DAO to parent \");", "return;"]
}
```

The replaced code is in `dao_input_storing`, after the route is stored and just before the DAO is sent to the parent. The messages that remove a route (*No-Path* DAOs) are still forwarded.

## Effect

The table shows the ratio of the replies from the root that the sensors receive, in two networks of 14 sensors and a malicious one, 40 meters apart from each other. In the grid (4 x 4), the malicious mote is next to the corner of the root. In the corridor (2 x 8), it is 2 hops away from the root.

**Network** | **Without the attack** | **With `drop-dao`** | **With `decreased-rank` too**
--- | --- | --- | ---
grid | 100% | 61% | 30%
corridor | 100% | 28% | 26%

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

In the corridor, only the 3 or 4 sensors that are the closest to the root still receive its replies. In all cases, the root receives nearly all the messages of the sensors: the attack cannot be seen from the root if it does not expect replies.

## Detection

Count the different motes advertised by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap \
    -Y "icmpv6.type == 155 && icmpv6.code == 2 && icmpv6.rpl.opt.transit.pathlifetime > 0" \
    -T fields -e wpan.src64 -e icmpv6.rpl.opt.target.prefix | sort -u | cut -f1 | uniq -c
      [...]
      2 c1:0c:00:00:00:00:00:02
      [...]
     10 c1:0c:00:00:00:00:00:05
      [...]
      1 c1:0c:00:00:00:00:00:0f
```

In the corridor, the malicious mote (`0f`) only advertises itself, while its child (`05`) advertises 10 motes. A mote should advertise at least the motes that its children advertise. Without the attack, `0f` advertises 11 motes.

## Reference

- [A lightweight distributed detection algorithm for DDAO attack on RPL routing protocol in Internet of Things](https://web.njit.edu/~ea442/A%20lightweight%20distributed%20detection%20algorithm%20for%20DDAO%20attack.pdf)
