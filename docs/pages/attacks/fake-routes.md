The malicious mote advertises routes to motes that do not exist, which fills the routing tables. This attack is also called *routing table overload*.

## How It Works

**Category**: Resources | Direct attack

**Targeted in RPL**: the **routing tables** of the ancestors, filled by **DAO** messages

![Schematic of the attack: fake routes](../img/attack-fake-routes.svg)

In the storing mode of RPL, each mote keeps the routes to the motes below it. It learns these from the DAO messages that go up to the root.

The malicious mote sends a DAO per second for a random address. Its ancestors, up to the root, add these routes until their table is full. There is then no room for the legitimate routes that come later, so the root cannot reach these motes.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=fake-routes mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"fake-routes": {
  "rpl-timers.c": ["/* Handle DIS. */", "if(dag != NULL && dag->preferred_parent != NULL) { uip_ipaddr_t target; uip_ipaddr_copy(&target, &dag->dag_id); target.u16[7] = random_rand(); dao_output_target(dag->preferred_parent, &target, RPL_DEFAULT_LIFETIME); }"]
}
```

- The replaced line is a comment in the function called every second.
- `dao_output_target` advertises a route to the given address. This is the one of the root, with its last 2 bytes replaced by a random number.

## Effect

In this simulation, the root receives all the messages, but motes 4 and 7 do not get any reply:

![Delivery ratio with the fake routes](../img/demo-fake-routes-application.png)

These motes joined the network last, after 30 and 39 seconds, while the table of the root was full after 33 seconds. The routes that were already there are kept. The earlier the malicious mote starts, the more motes are thus affected. The routing table has room for one route per mote (see `NETSTACK_MAX_ROUTE_ENTRIES` in `project-conf.h`).

Only the **downward** traffic is affected. An application that never sends anything to the motes would not notice the attack.

## Detection

Count the different addresses advertised by each mote in its DAO messages (code 2):

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 2" \
    -T fields -e wpan.src64 -e icmpv6.rpl.opt.target.prefix | sort -u | cut -f1 | uniq -c
      2 c1:0c:00:00:00:00:00:01
      [...]
      1 c1:0c:00:00:00:00:00:0a
    152 c1:0c:00:00:00:00:00:0b
```

A mote advertises itself and the motes below it, so there cannot be more addresses than motes. The root also logs `No space for more route entries`, which is in `data/rpl.log`.

## References

- [STIR: preventing routing table overload attacks in RPL's storing mode](https://repository.tudelft.nl/file/File_81d9d73b-0184-416b-aae7-3816be19422c?preview=1)
- [LiSec-RTF: Reinforcing RPL Resilience Against Routing Table Falsification Attack in 6LoWPAN](https://arxiv.org/abs/2506.17911)
