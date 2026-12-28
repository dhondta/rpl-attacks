The malicious mote increases the version of the DODAG, which forces the whole network to rebuild its routes.

## How It Works

**Category**: Resources | Indirect attack

**Targeted in RPL**: the **version number** of the DODAG, which triggers its **global repair**

![Schematic of the attack: version number](../img/attack-version-number.svg)

The DODAG has a version number, which every mote copies in its DIO messages. Only the root should increase it, for asking a *global repair*: when a mote receives a DIO with a higher version, it leaves its parents and joins the new version of the DODAG.

By default, nothing protects this number. The malicious mote increases it each time that it sends a DIO, and its neighbors propagate it.

## Building Block

```json
"increased-version": {
  "rpl-icmp6.c": ["dag->version;", "dag->version++;"]
}
```

The replaced code is in `dio_output`, where the version is written in the DIO.

## Effect

In this simulation, the legitimate motes spend 4 times as long transmitting and 5 times as long receiving. Beware of the different scales.

Without the attack | With the attack
:---:|:---:
![Radio activity without the version attack](../img/demo-versioning-without.png) | ![Radio activity with the version attack](../img/demo-versioning-with.png)

Unlike the [hello flood](hello-flood.md), the effect is not limited to the neighbors of the malicious mote, as the other motes propagate the new version. The animation in `results/wsn-with-malicious.gif` shows the changes of parent.

## Detection

Show which mote is the first one to use each version:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 1" \
    -T fields -e frame.time_relative -e wpan.src64 -e icmpv6.rpl.dio.version | awk '!seen[$3]++'
2.433056000     c1:0c:00:00:00:00:00:00 240
30.076604000    c1:0c:00:00:00:00:00:0b 241
30.475041000    c1:0c:00:00:00:00:00:0b 242
33.209400000    c1:0c:00:00:00:00:00:0b 243
[...]
```

Without the attack, there is a single version, which comes from the root. A real root can also notice it: RPL Classic logs `Root received inconsistent DIO version number`, which is in `data/rpl.log`.
