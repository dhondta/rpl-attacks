The malicious mote forwards some messages and drops others. This attack, also called *grayhole*, is harder to notice than a [blackhole](blackhole.md), as losses also happen in a normal wireless network.

## How It Works

**Category**: Topology | Isolation

**Targeted in RPL**: the **rank**, for attracting the messages, then the **upward forwarding**, that is, the transmission of the messages to the preferred parent

![Schematic of the attack: selective forwarding](../img/attack-selective-forwarding.svg)

Like the blackhole, the attack combines two building blocks:

1. [`decreased-rank`](decreased-rank.md) attracts the traffic, by advertising the rank of the root.
2. `selective-forwarding` drops about half of the messages that the mote should forward, chosen at random.

The malicious mote still sends its own messages, including those of RPL. Hence, it stays in the DODAG.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,selective-forwarding mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"selective-forwarding": {
  "rpl-ext-header.c": [
    ["#include \"net/packetbuf.h\"", "#include \"net/packetbuf.h\"\n#include \"lib/random.h\""],
    ["/* Update HBH option at forwarders. */", "if(random_rand() % 100 < 50) { return 0; }"]
  ]
}
```

- The first replacement includes the random number generator of Contiki-NG.
- The second one is at the same place as the one of `drop-messages`, which is only reached by the packets that the mote forwards.

Building blocks have no parameters. For dropping another proportion of the messages, change `50` (percent) in `templates/building-blocks.json`.

`selective-forwarding` and `drop-messages` replace the same line, so these [cannot be combined](../building-blocks.md#altering-code).

## Effect

The campaign `examples/dropping-messages.json` compares three attacks on the same network, each with three malicious motes. For running it, copy it to your experiments folder:

```shell-session
rpl-attacks$ cp examples/dropping-messages.json ~/Experiments/
```

Then, in the console:

```shell-session
user@host:rpl-attacks>> make_all dropping-messages
user@host:rpl-attacks>> wait
user@host:rpl-attacks>> run_all dropping-messages
```

In this simulation, eight motes choose a malicious one (in red) as their parent:

![DODAG with selective forwarding](../img/demo-selective-dodag.png)

**Attack** | **Messages received by the root** | **Delivery ratio and latency**
--- | --- | ---
Decreased rank only | 222 of 222 | ![Delivery ratio with the decreased rank](../img/demo-dropping-forwarded.png)
Selective forwarding | 151 of 222 | ![Delivery ratio with selective forwarding](../img/demo-dropping-selective.png)
Blackhole | 75 of 223 | ![Delivery ratio with the blackhole](../img/demo-dropping-blackhole.png)

The network is the same but not its evolution, so a mote can choose another parent from one simulation to the other. For instance, mote 7 is only affected by the blackhole.

## Detection

Count the messages addressed to the root that each mote received from others and sent:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "udp && ipv6.dst == ::c30c:0:0:0" \
    -T fields -e wpan.src64 -e wpan.dst64 | awk '{sent[$1]++; received[$2]++}
    END {for (m in received) print m, "received:", received[m], "sent:", sent[m]+0}' | sort
c1:0c:00:00:00:00:00:00 received: 151 sent: 0
c1:0c:00:00:00:00:00:03 received: 20 sent: 38
c1:0c:00:00:00:00:00:0d received: 37 sent: 15
c1:0c:00:00:00:00:00:0e received: 42 sent: 19
c1:0c:00:00:00:00:00:0f received: 74 sent: 42
```

A legitimate mote sends the messages that it received in addition to its own, like mote 3. The malicious ones (13 to 15, that is, `0d` to `0f`) send fewer messages than they received. With the blackhole, they send none.
