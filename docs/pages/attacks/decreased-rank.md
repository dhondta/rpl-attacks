The malicious mote advertises the same rank as the root, for attracting the traffic of other motes.

> **Credit**: Many thanks to [Nicolas Müller](https://github.com/mueller91), for documenting this building block and also providing a few improvements to some core modules of the framework.

## How It Works

The rank of a mote increases with its distance from the root. Each mote advertises its rank in its DIO messages and chooses a parent according to the ranks that it receives and the quality of the links.

The malicious mote advertises the rank of the root, while it keeps its own rank internally. Hence, it still has a parent to forward the traffic to, and the motes that are out of the range of the root prefer it to legitimate ones.

The attack does no damage on its own, but it is the first step of others: eavesdropping, or dropping the messages like in the [tutorial](../tutorial.md).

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
