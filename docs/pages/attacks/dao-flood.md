The malicious mote keeps sending DAO messages, that all the motes up to the root forward. This attack is also called *DAO insider attack*.

## How It Works

**Category**: Resources | Direct attack

**Targeted in RPL**: the **DAO** messages, that all the ancestors process and **forward up to the root**

![Schematic of the attack: DAO flood](../img/attack-dao-flood.svg)

A mote sends a DAO message to its parent for advertising the route to itself. In the storing mode of RPL, the parent adds the route to its table, then sends a DAO to its own parent, and so on up to the root.

The malicious mote sends 5 of them per second. Unlike the [hello flood](hello-flood.md), which only affects the neighbors, this one affects the **whole path** to the root. The further the malicious mote, the more motes are affected.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=dao-flood mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"dao-flood": {
  "rpl-timers.c": ["ctimer_reset(&periodic_timer);", "if(dag != NULL && dag->preferred_parent != NULL) { int i; for(i = 0; i < 5; i++) { dao_output(dag->preferred_parent, RPL_DEFAULT_LIFETIME); } } ctimer_reset(&periodic_timer);"]
}
```

The replaced line is at the end of the function called every second. `i < 5` sets the number of DAOs per second.

## Effect

In this simulation, the root and the sensors spend 5 times as long receiving messages, on average. Beware of the different scales.

Without the attack | With the attack
:---:|:---:
![Radio activity without the DAO flood](../img/demo-dao-flood-without.png) | ![Radio activity with the DAO flood](../img/demo-dao-flood-with.png)

The malicious mote is next to the root most of the time, so the other motes mainly receive its messages without forwarding them. When it is 3 hops away from the root, each of the two motes in between forwards nearly all of them.

## Detection

Count the DAO messages (code 2) sent by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 2" \
    -T fields -e wpan.src64 | sort | uniq -c
      9 c1:0c:00:00:00:00:00:01
      9 c1:0c:00:00:00:00:00:02
    136 c1:0c:00:00:00:00:00:03
      [...]
    893 c1:0c:00:00:00:00:00:0b
```

Mote 3 was the parent of the malicious one (`0b`) for a while, hence it forwarded a part of its DAOs. Beware of not accusing a legitimate mote: the origin is the address advertised in the message (`icmpv6.rpl.opt.target.prefix`).

## Reference

- [Addressing DAO Insider Attacks in IPv6-Based Low-Power and Lossy Networks](https://arxiv.org/abs/2303.00260)
