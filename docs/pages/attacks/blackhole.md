The malicious mote attracts the traffic of other motes, then drops it. The root does not receive anything from these anymore.

## How It Works

**Category**: Topology | Isolation

**Targeted in RPL**: the **rank**, for attracting the messages, then the **upward forwarding**, that is, the transmission of the messages to the preferred parent

![Schematic of the attack: blackhole](../img/attack-blackhole.svg)

The attack combines two building blocks:

1. [`decreased-rank`](decreased-rank.md) attracts the traffic, by advertising the rank of the root.
2. `drop-messages` drops the messages that the mote should forward.

The malicious mote still sends its own messages, including those of RPL. Hence, it stays in the DODAG and looks like a good parent.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,drop-messages mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"drop-messages": {
  "rpl-ext-header.c": ["/* Update HBH option at forwarders. */", "return 0;"]
}
```

The replaced line is in `rpl_ext_header_update`, which is called for each packet to be sent. The packet is dropped if it returns 0. This place is only reached by the packets that the mote forwards ; the [tutorial](../tutorial.md) explains how to find it.

Used alone, `drop-messages` only affects the motes that happen to choose the malicious mote as their parent. For dropping only a part of the messages, see [*Selective forwarding*](selective-forwarding.md).

## Effect

In this simulation, motes 4, 7 and 9 choose the malicious mote (in red) as their parent:

Without the attack | With the attack
:---:|:---:
![DODAG without the blackhole](../img/demo-blackhole-dodag-without.png) | ![DODAG with the blackhole](../img/demo-blackhole-dodag-with.png)

The root receives 52 of 67 messages, instead of all of them. The first messages of mote 9 arrived, as it was not behind the malicious mote yet.

Without the attack | With the attack
:---:|:---:
![Delivery ratio without the blackhole](../img/demo-blackhole-application-without.png) | ![Delivery ratio with the blackhole](../img/demo-blackhole-application-with.png)

The messages from the root to these motes are dropped too, if they go through the malicious mote.

## Detection

Show the hops of the messages addressed to the root (sender, then receiver):

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "udp && ipv6.dst == ::c30c:0:0:0" \
    -T fields -e wpan.src64 -e wpan.dst64 | sort | uniq -c
     11 c1:0c:00:00:00:00:00:01 c1:0c:00:00:00:00:00:00
     13 c1:0c:00:00:00:00:00:02 c1:0c:00:00:00:00:00:00
      7 c1:0c:00:00:00:00:00:03 c1:0c:00:00:00:00:00:00
      5 c1:0c:00:00:00:00:00:04 c1:0c:00:00:00:00:00:0b
      6 c1:0c:00:00:00:00:00:05 c1:0c:00:00:00:00:00:02
     14 c1:0c:00:00:00:00:00:06 c1:0c:00:00:00:00:00:00
      5 c1:0c:00:00:00:00:00:07 c1:0c:00:00:00:00:00:0b
      8 c1:0c:00:00:00:00:00:08 c1:0c:00:00:00:00:00:00
      2 c1:0c:00:00:00:00:00:09 c1:0c:00:00:00:00:00:01
      5 c1:0c:00:00:00:00:00:09 c1:0c:00:00:00:00:00:0b
      7 c1:0c:00:00:00:00:00:0a c1:0c:00:00:00:00:00:06
```

The malicious mote (`0b`) receives 15 messages but never appears as a sender, while mote 6 forwards the messages of mote 10 (`0a`) in addition to its own.
