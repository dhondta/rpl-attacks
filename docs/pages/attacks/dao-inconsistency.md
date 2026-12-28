The malicious mote drops the messages that go down and has the corresponding routes removed.

## How It Works

**Category**: Topology | Isolation

**Targeted in RPL**: the **downward forwarding** and the **routing tables** of the ancestors, whose routes are removed by *No-Path* **DAO** messages

![Schematic of the attack: DAO inconsistency](../img/attack-dao-inconsistency.svg)

In the storing mode of RPL, each mote keeps the routes to the motes below it. When a mote receives a message for which it has no route anymore, this is an *inconsistency*: it drops the message and reports the error to its parent, which removes the route.

The malicious mote reports this error for each message that goes down, while it has a valid route. With Contiki-NG, the error is reported with a *No-Path* DAO, that the motes up to the root also apply. They do not have any route to the destination until it sends a DAO again.

Unlike with the [DAO dropping](drop-dao.md), the routes are first created normally, then removed when they are used. The messages to the root are not affected.

For affecting more motes, the attack can be combined with [`decreased-rank`](decreased-rank.md):

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,dao-inconsistency mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"dao-inconsistency": {
  "rpl-ext-header.c": ["LOG_INFO(\"Updating RPL option\\n\");", "if(rpl_opt->flags & RPL_HDR_OPT_DOWN) { parent = rpl_get_parent((uip_lladdr_t *)packetbuf_addr(PACKETBUF_ADDR_SENDER)); if(parent != NULL) { rpl_schedule_unicast_dao_immediately(instance, parent, &UIP_IP_BUF->destipaddr, RPL_ZERO_LIFETIME); } return 0; }"]
}
```

The replaced line is in `update_hbh_header`, which is called for each forwarded message. The flag `RPL_HDR_OPT_DOWN` tells that the message is going down.

!!! info "Difference with the standard"

    RFC 6550 sends the message back to the parent with a *Forwarding-Error* flag. Contiki-NG does not support this and sends a *No-Path* DAO instead, like this building block.

## Effect

The table shows the ratio of the replies from the root that the sensors receive, in two networks of 14 sensors and a malicious one, 40 meters apart from each other. In the grid (4 x 4), the malicious mote is next to the corner of the root. In the corridor (2 x 8), it is 2 hops away from the root.

**Network** | **Without the attack** | **With `dao-inconsistency`**
--- | --- | ---
grid | 100% | 56%
corridor | 100% | 28%

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

The root receives nearly all the messages of the sensors.

## Detection

Count the *No-Path* DAOs sent by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap \
    -Y "icmpv6.type == 155 && icmpv6.code == 2 && icmpv6.rpl.opt.transit.pathlifetime == 0" \
    -T fields -e wpan.src64 | sort | uniq -c | sort -rn
     71 c1:0c:00:00:00:00:00:0f
     31 c1:0c:00:00:00:00:00:02
      4 c1:0c:00:00:00:00:00:08
      [...]
```

In the corridor, the malicious mote is `0f`. Mote `02` is its parent, which forwards these messages. Without the attack, each mote sends at most 2 of them.

## Reference

- [RFC 6550, section 11.2.2.3](https://datatracker.ietf.org/doc/html/rfc6550#section-11.2.2.3): DAO inconsistency detection and recovery
