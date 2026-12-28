The malicious mote keeps repairing its routes for no reason, which disturbs the motes below it.

## How It Works

**Category**: Resources | Indirect attack

**Targeted in RPL**: the **local repair**, which changes the **preferred parent** and increases the **DTSN**

![Schematic of the attack: local repair](../img/attack-local-repair.svg)

When a mote detects a problem with its routes, it can start a *local repair*: it forgets its parents, chooses a new one and asks its children to send their DAO messages again.

The malicious mote does this every 10 seconds. Each time:

- it asks its parent to remove its route (*No-Path* DAO), then advertises it again ;
- its children send their DAOs again, that the motes up to the root forward ;
- it sends its DIO messages more often.

Alone, the attack mostly consumes resources. It is more harmful with [`decreased-rank`](decreased-rank.md): the children of the malicious mote then have a lower rank than its real one. After a repair, it can thus choose one of them as its parent, which creates a loop. The messages are lost until RPL detects it.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,local-repair mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"local-repair": {
  "rpl-timers.c": ["rpl_purge_dags();", "rpl_purge_dags(); { static int n; if(dag != NULL && ++n % 10 == 0) { rpl_local_repair(dag->instance); } }"]
}
```

The replaced code is in `handle_periodic_timer`, which is called every second. Change `10` for tuning the interval between the repairs.

## Effect

In two networks of 14 sensors and a malicious one, 40 meters apart from each other (a grid of 4 x 4 and a corridor of 2 x 8, with the malicious mote respectively 1 and 2 hops away from the root):

**Network** | **Indicator** | **Without the attack** | **With `local-repair`** | **With `decreased-rank` too**
--- | --- | --- | --- | ---
grid | messages received by the root | 100% | 97% | 85%
grid | DAOs sent by the other motes | 179 | 324 | 341
corridor | messages received by the root | 100% | 96% | 79%
corridor | DAOs sent by the other motes | 139 | 297 | 272

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

With `decreased-rank` alone, nearly no message is lost. The combined attack depends on whether a loop appears: from 75 to 94% of the messages were received, depending on the simulation.

## Detection

Count the *No-Path* DAOs sent by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap \
    -Y "icmpv6.type == 155 && icmpv6.code == 2 && icmpv6.rpl.opt.transit.pathlifetime == 0" \
    -T fields -e wpan.src64 | sort | uniq -c
      8 c1:0c:00:00:00:00:00:02
      [...]
      6 c1:0c:00:00:00:00:00:08
      [...]
     18 c1:0c:00:00:00:00:00:0f
```

This is the corridor with both building blocks, where the malicious mote is `0f`. Without the attack, each mote sends at most 2 of them.

## Reference

- [Enhancing Routing Security in IoT: Performance Evaluation of RPL's Secure Mode under Attacks](https://arxiv.org/pdf/2004.07815) (its related work compares the effects of the local repair and of the decreased rank)
