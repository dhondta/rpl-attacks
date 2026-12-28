The malicious mote keeps asking its neighbors for routing information, which exhausts their resources.

## How It Works

**Category**: Resources | Direct attack

**Targeted in RPL**: the **Trickle timer** of the neighbors, reset by multicast **DIS** messages

![Schematic of the attack: hello flood](../img/attack-hello-flood.svg)

A mote that wants to join a network sends a DIS message (DODAG Information Solicitation). When a mote receives a *multicast* DIS, it resets its Trickle timer, thus sends DIO messages at the highest rate again. This is useful when a new mote arrives, but costly if it never stops.

Normally, a mote stops sending DIS messages once it joined the network. The malicious mote never stops: it tries to send 20 of them every second. In the simulation below, about 8 per second are really transmitted.

## Building Block

```json
"hello-flood": {
  "RPL_CONF_DIS_INTERVAL": 0,
  "RPL_CONF_DIS_START_DELAY": 0,
  "rpl-timers.c": ["next_dis++;", "next_dis++; int i=0; while (i<20) {i++; dis_output(NULL);}"]
}
```

- The constants make the mote start immediately.
- The replaced line is in the function called every second for handling the DIS messages.

## Effect

In this simulation, the legitimate motes spend 6 times as long receiving messages. Beware of the different scales.

Without the attack | With the attack
:---:|:---:
![Radio activity without the flood](../img/demo-flooding-without.png) | ![Radio activity with the flood](../img/demo-flooding-with.png)

Only the neighbors of the malicious mote receive its messages. The effect is thus local, unless [several motes](../commands.md#options-of-make) flood the network.

The attack also takes CPU time. In another simulation, made with the [`energest`](../report.md#cpu-time) option, the CPU of the legitimate motes is active twice as long (3.6% of the time instead of 1.8%, on average):

Without the attack | With the attack
:---:|:---:
![CPU time without the flood](../img/demo-cpu-without.png) | ![CPU time with the flood](../img/demo-cpu-with.png)

## Detection

Count the DIS messages (code 0) sent by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 0" \
    -T fields -e wpan.src64 | sort | uniq -c
      1 c1:0c:00:00:00:00:00:01
      [...]
      1 c1:0c:00:00:00:00:00:0a
    944 c1:0c:00:00:00:00:00:0b
```

The legitimate motes send a single one before joining the network.

## Variant

A *unicast* DIS makes the neighbor answer with a DIO, without resetting its timer. See `dis_input` in `rpl-icmp6.c`.
