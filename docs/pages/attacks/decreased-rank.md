The malicious mote advertises the same rank as the root, for attracting the traffic of other motes.

> **Credit**: Many thanks to [Nicolas Müller](https://github.com/mueller91), for documenting this building block and also providing a few improvements to some core modules of the framework.

## How It Works

**Category**: Traffic | Misappropriation

**Targeted in RPL**: the **rank** in the **DIO** messages, which determines the **preferred parent** of the other motes

![Schematic of the attack: decreased rank](../img/attack-decreased-rank.svg)

The rank of a mote increases with its distance from the root. Each mote advertises its rank in its DIO messages and chooses a parent according to the ranks that it receives and the quality of the links.

The malicious mote advertises the rank of the root, while it keeps its own rank internally. Hence, it still has a parent to forward the traffic to, and the motes that are out of the range of the root prefer it to legitimate ones.

On its own, the attack does not prevent the messages from reaching the root, but it is the first step of others: eavesdropping, or dropping the messages like the [blackhole](blackhole.md).

## Building Block

```json
"decreased-rank": {
  "rpl-icmp6.c": ["set16(buffer, pos, dag->rank);", "set16(buffer, pos, ROOT_RANK(instance));"]
}
```

The replaced code is in `dio_output`, where the rank is written in the DIO.

!!! info "Coming from Contiki OS"

    This attack was made by altering `RPL_CONF_MIN_HOPRANKINC`, `RPL_MAX_RANKINC` and `INFINITE_RANK`, which has no effect with Contiki-NG.

## Effect

In this simulation, mote 4 chooses the malicious mote (in red) as its parent. The traffic of motes 4 and 10 now goes through it.

Without the attack | With the attack
:---:|:---:
![DODAG without the rank attack](../img/demo-rank-without.png) | ![DODAG with the rank attack](../img/demo-rank-with.png)

In the other direction, a part of the messages from the root can be lost in larger networks: with 14 sensors and several hops, 13 to 17% of the replies did not arrive, against nearly none without the attack.

The effect depends on the positions: motes in the range of the root have no reason to change. If the malicious mote attracts nobody, [move it](../troubleshooting.md#the-attack-has-no-visible-effect) or use several ones.

## Detection

Show the lowest rank advertised by each mote:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 1" \
    -T fields -e wpan.src64 -e icmpv6.rpl.dio.rank | sort -k1,1 -k2,2n | sort -u -k1,1
c1:0c:00:00:00:00:00:00 128
c1:0c:00:00:00:00:00:01 288
[...]
c1:0c:00:00:00:00:00:0a 434
c1:0c:00:00:00:00:00:0b 128
```

Only the root (mote 0) should advertise a rank of 128. Beware that `data/rpl.log` shows the real rank of the malicious mote, not the one that it advertises.
