The malicious mote pretends to be many motes, whose requests its neighbors keep answering.

## How It Works

**Category**: Traffic | Misappropriation (identity)

**Targeted in RPL**: the **neighbor table**, updated by unicast **DIS** messages, and the **DIO** messages sent as an answer

![Schematic of the attack: sybil](../img/attack-sybil.svg)

A mote can ask a single neighbor for routing information, with a *unicast* DIS message. The neighbor adds it to its neighbor table, then answers with a DIO.

Every second, the malicious mote sends such a DIS to each of its possible parents, each time with another random IPv6 address. These motes thus:

- answer with a DIO each time ;
- keep replacing the malicious mote in their neighbor table, as all these addresses share the same radio link. The routes and the parents that rely on it are lost.

Unlike with the [hello flood](hello-flood.md), the Trickle timer is not reset, and each request seems to come from a new mote.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=sybil mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"sybil": {
  "rpl-timers.c": ["rpl_recalculate_ranks();", "rpl_recalculate_ranks(); { uip_ds6_addr_t *me = uip_ds6_get_link_local(-1); rpl_parent_t *p; for(p = nbr_table_head(rpl_parents); p != NULL && me != NULL; p = nbr_table_next(rpl_parents, p)) { uint16_t id = me->ipaddr.u16[7]; if(rpl_parent_get_ipaddr(p) != NULL) { me->ipaddr.u16[7] = random_rand(); dis_output(rpl_parent_get_ipaddr(p)); me->ipaddr.u16[7] = id; } } }"]
}
```

- The replaced line is in the function called every second.
- The end of the IPv6 address of the malicious mote is replaced by a random number while it sends the DIS, then restored.

## Effect

In two networks of 14 sensors and a malicious one, 40 meters apart from each other. In the grid (4 x 4), the malicious mote is next to the corner of the root. In the corridor (2 x 8), it is 2 hops away from the root.

**Indicator** | **Grid without** | **Grid with** | **Corridor without** | **Corridor with**
--- | --- | --- | --- | ---
DIOs sent by the other motes | 154 | 513 | 129 | 522
time spent receiving | 0.40% | 0.60% | 0.39% | 0.63%
time spent transmitting | 0.13% | 0.20% | 0.13% | 0.23%
messages received by the root | 116 | 101 | 108 | 86

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

Most of the missing messages are not lost but never sent, as some motes have no parent for a while.

## Detection

Count the IPv6 addresses that each mote uses:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code <= 1" \
    -T fields -e wpan.src64 -e ipv6.src | sort -u | cut -f1 | uniq -c
      [...]
      1 c1:0c:00:00:00:00:00:0e
    263 c1:0c:00:00:00:00:00:0f
```

A legitimate mote uses a single one. An attacker that also forges the link-layer address would not be detected this way.

## Reference

- [RFC 7416, section 7.2.3](https://datatracker.ietf.org/doc/html/rfc7416#section-7.2.3): countering identity (including Sybil) attacks
