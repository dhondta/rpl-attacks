The malicious mote marks the messages that it forwards as errors, so that a legitimate mote drops them.

## How It Works

**Category**: Resources | Indirect attack

**Targeted in RPL**: the **RPL option** of the forwarded messages, whose flags O (*down*) and R (*rank error*) are used for the **loop detection**

![Schematic of the attack: inconsistency](../img/attack-inconsistency.svg)

Data packets carry an RPL option for detecting loops, with two flags among others:

- `O` tells that the packet goes down, that is, away from the root.
- `R` tells that a previous mote already noticed an inconsistency between this direction and the ranks.

The malicious mote sets both in the packets that go up. The next mote receives a packet that should go down from a mote below it, which is inconsistent. As this was already noticed once, it drops the packet and resets its Trickle timer, thus sends more DIO messages.

The result is the same as with a [blackhole](blackhole.md), but the malicious mote is seen forwarding everything. Like the blackhole, the attack is combined with [`decreased-rank`](decreased-rank.md) for attracting the traffic:

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=decreased-rank,inconsistency mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"inconsistency": {
  "rpl-ext-header.c": ["LOG_DBG(\"RPL option going up\\n\");", "rpl_opt->flags |= RPL_HDR_OPT_DOWN | RPL_HDR_OPT_RANK_ERR;"]
}
```

The replaced line is only reached by the packets that the mote forwards up. It only logs a message. The messages of the malicious mote itself and those that go down are not affected.

## Effect

In this simulation, motes 4 and 7 go through the malicious mote (11). The root receives 89 of 107 messages, and none from these two:

![Delivery ratio with the inconsistencies](../img/demo-inconsistency-application.png)

## Detection

Show the packets with the `R` flag, with their sender and their receiver:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "udp && ipv6.opt.rpl.flag.r == 1" \
    -T fields -e wpan.src64 -e wpan.dst64 | sort | uniq -c
     19 c1:0c:00:00:00:00:00:0b c1:0c:00:00:00:00:00:00
```

There are none without the attack. The method used for [selective forwarding](selective-forwarding.md#detection), which compares the messages received and sent by each mote, does not notice anything here.

The mote that drops the packets logs `Rank error signaled in RPL option!`, which is in `data/rpl.log`.

## Reference

- [Addressing DODAG inconsistency attacks in RPL networks](https://hal.archives-ouvertes.fr/hal-01090986)
