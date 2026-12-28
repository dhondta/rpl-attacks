The malicious mote makes its neighbors stay silent, so that the motes behind them do not discover the network.

## How It Works

**Category**: Topology | Isolation

**Targeted in RPL**: the **redundancy counter** of the Trickle algorithm, which decides whether a mote sends its **DIO** messages

![Schematic of the attack: DIO suppression](../img/attack-dio-suppression.svg)

The motes advertise the DODAG with DIO messages. For saving energy, a mote does not send its DIO if it already heard enough consistent ones from its neighbors since the beginning of the current interval (10 by default), as its own would be redundant. This is part of the Trickle algorithm.

The malicious mote sends 8 DIOs per second. Its neighbors then consider theirs as redundant. The motes that are only in the range of these neighbors receive no DIO, so they cannot join the network.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=dio-suppression mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"dio-suppression": {
  "rpl-timers.c": [
    ["static uint16_t next_dis;", "static uint16_t next_dis;\n\nstatic struct ctimer flood_timer;\nstatic void\nflood_dio(void *ptr)\n{\n  rpl_dag_t *dag = rpl_get_any_dag();\n  if(dag != NULL) { dio_output(dag->instance, NULL); }\n  ctimer_reset(&flood_timer);\n}"],
    ["ctimer_set(&periodic_timer, CLOCK_SECOND, handle_periodic_timer, NULL);", "ctimer_set(&periodic_timer, CLOCK_SECOND, handle_periodic_timer, NULL);\n  ctimer_set(&flood_timer, CLOCK_SECOND / 8, flood_dio, NULL);"]
  ]
}
```

- The first replacement adds a function that sends a DIO, then starts its timer again.
- The second one starts this timer with the one of RPL Classic. `CLOCK_SECOND / 8` sets the number of DIOs per second.

This rate is needed because of the first DIO of a mote, sent 2 to 4 seconds after joining: the 10 consistent ones must be heard before. With 5 per second, some motes still send it, so the motes behind them can join. The published attack aims at being discreet ; this one is not.

## Effect

In this simulation, motes 4 and 5 are out of the range of the malicious mote (6). They never join the network, while the root receives all the messages of the others:

Without the attack | With the attack
:---:|:---:
![DODAG without the suppression](../img/demo-suppression-without.png) | ![DODAG with the suppression](../img/demo-suppression-with.png)

Mote 5 is next to the root, but the root is silent too.

In a dense network, all the motes can still join, as each one has several neighbors and some of them are not affected. The attack also takes energy, like the [hello flood](hello-flood.md): in the same simulation, the motes spend 10 times as long receiving.

## Detection

Count the multicast DIO messages (code 1) sent by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap \
    -Y "icmpv6.type == 155 && icmpv6.code == 1 && wpan.dst16 == 0xffff" -T fields -e wpan.src64 | sort | uniq -c
      1 c1:0c:00:00:00:00:00:00
   1402 c1:0c:00:00:00:00:00:06
```

The root only sent one and the other motes none. Without the attack, each mote sends 5 to 8 of them.

## Reference

- [DIO Suppression Attack Against Routing in the Internet of Things](https://ieeexplore.ieee.org/abstract/document/8008736)
