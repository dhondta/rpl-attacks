The malicious mote makes the motes below it send their DAO messages again and again.

## How It Works

**Category**: Resources | Indirect attack

**Targeted in RPL**: the **DTSN** in the DIO messages, which asks the children for their **DAO** messages

![Schematic of the attack: DAO induction](../img/attack-dao-induction.svg)

The DIO messages contain a counter, the DTSN (*Destination Advertisement Trigger Sequence Number*). When a parent increases it, its children send their DAOs again, for example for repairing the routes.

The malicious mote increases it in each DIO, and sends a DIO about every 4 seconds. Its children thus keep sending DAOs, that the motes up to the root forward. The malicious mote itself does not send much, unlike with a [DAO flood](dao-flood.md).

Only its children are affected, hence the attack is combined with [`decreased-rank`](decreased-rank.md) for having more of them:

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,dao-induction mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"dao-induction": {
  "rpl-icmp6.c": ["buffer[pos++] = instance->dtsn_out;", "RPL_LOLLIPOP_INCREMENT(instance->dtsn_out); buffer[pos++] = instance->dtsn_out;"],
  "rpl-timers.c": ["time = 1UL << instance->dio_intcurrent;", "time = 1UL << 12;"]
}
```

- The replacement in `rpl-icmp6.c` increases the counter each time it is written in a DIO.
- The one in `rpl-timers.c` keeps the interval between two DIOs at 2^12 milliseconds, while it normally doubles each time.

## Effect

In this simulation, motes 4 and 7 choose the malicious mote (11) as their parent. The table shows the number of DAO messages sent, including those forwarded for other motes:

**Mote** | **Without the attack** | **With the attack**
--- | --- | ---
4 | 6 | 25
7 | 5 | 24
the 8 other sensors | 66 | 61

On average, the root and the sensors spend two thirds more time receiving messages. This is less than with a flood, but harder to notice. The root still receives all the messages.

## Detection

Count the different values of the DTSN used by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 1" \
    -T fields -e wpan.src64 -e icmpv6.rpl.dio.dtsn | sort -u | cut -f1 | uniq -c
      6 c1:0c:00:00:00:00:00:00
      [...]
     11 c1:0c:00:00:00:00:00:04
      [...]
     46 c1:0c:00:00:00:00:00:0b
```

Without the attack, there are 4 to 7 per mote. The children of the malicious mote also increase theirs, as the motes below them must advertise their routes again too.

## Reference

- [The DAO Induction Attack Against the RPL-based Internet of Things](https://arxiv.org/pdf/2003.11061)
