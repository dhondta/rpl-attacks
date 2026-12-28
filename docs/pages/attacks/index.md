# Attacks

The framework comes with seventeen attacks. Nearly all of them rely on [building blocks](../building-blocks.md), that is, small modifications of RPL Classic for the malicious motes. The page of each attack has a schematic that shows how it works and what it targets in RPL.

[![Taxonomy of the attacks against RPL, with the seventeen attacks covered by the framework](../img/taxonomy.svg)](../img/taxonomy.svg)

*Extended from [A Taxonomy of Attacks in RPL-based Internet of Things](https://inria.hal.science/hal-01207859v1) (A. Mayzaud, R. Badonnel and I. Chrisment). `decreased-rank` appears twice, as it also attracts the traffic like a sinkhole.*

The figure classifies the attacks by their goal, while this table shows what they affect in our simulations:

**Attack** | **Building block** | **Target** | **Main effect**
--- | --- | --- | ---
[Hello flood](hello-flood.md) | `hello-flood` | resources | the neighbors receive and send much more messages
[Version number](version-number.md) | `increased-version` | resources and topology | the whole network rebuilds its routes again and again
[Decreased rank](decreased-rank.md) | `decreased-rank` | topology and traffic | the traffic goes through the malicious mote
[Blackhole](blackhole.md) | `decreased-rank` and `drop-messages` | traffic | the messages that go through the malicious mote are lost
[Selective forwarding](selective-forwarding.md) | `decreased-rank` and `selective-forwarding` | traffic | a part of these messages is lost
[DIO suppression](dio-suppression.md) | `dio-suppression` | topology | the motes behind the neighbors of the malicious one cannot join the network
[Fake routes](fake-routes.md) | `fake-routes` | resources and traffic | some motes do not receive the messages from the root anymore
[Inconsistency](inconsistency.md) | `decreased-rank` and `inconsistency` | traffic | the messages that go through the malicious mote are dropped by the next one
[DAO flood](dao-flood.md) | `dao-flood` | resources | the whole path to the root receives and sends much more messages
[DAO induction](dao-induction.md) | `decreased-rank` and `dao-induction` | resources | the children of the malicious mote keep advertising their routes
[DAO dropping](drop-dao.md) | `drop-dao` | traffic | the motes below the malicious one do not receive the messages from the root anymore
[Local repair](local-repair.md) | `decreased-rank` and `local-repair` | resources and traffic | the motes keep updating their routes and a part of the messages is lost
[Worst parent](worst-parent.md) | `worst-parent` | topology and resources | the messages make a detour and the motes change their parent more often
[DAO inconsistency](dao-inconsistency.md) | `dao-inconsistency` | traffic | the messages that go down through the malicious mote are lost and their routes are removed
[Routing information replay](replay-dio.md) | `replay-dio` | topology and traffic | the motes choose wrong parents and a part of the messages is lost
[Sybil](sybil.md) | `sybil` | resources and topology | the neighbors keep answering to motes that do not exist
[Rogue root](rogue-root.md) | none (`mtype_malicious=root`) | topology and traffic | the motes join the DODAG of the malicious one

For running one of them:

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=hello-flood mtype_root=echo mtype_sensor=echo
user@host:rpl-attacks>> run my-simulation
```

With the `echo` motes, the report also shows the impact on the messages of an application, both to the root and back to the sensors.

## Combining Attacks

Attacks can be combined, e.g. `blocks=increased-version,decreased-rank`, provided that they do not replace the same line of RPL. In particular, `drop-messages` and `selective-forwarding` cannot be combined (see [*Building Blocks*](../building-blocks.md#altering-code)).

Several motes can perform the attack at the same time with `n_malicious` (see [*Commands*](../commands.md#options-of-make)).

## Detecting Attacks

The framework does not detect attacks but gives the data for testing a detection method: each experiment has a packet capture **with** and **without** the attack, in `data/output.pcap`. The page of each attack shows a simple indicator with [TShark](https://www.wireshark.org/docs/man-pages/tshark.html). In its output, the motes are identified by the end of their address, in hexadecimal: mote 11 is `c1:0c:00:00:00:00:00:0b` with `z1` motes.

These indicators rely on a capture of the whole network, which a real mote does not have.

## Other Attacks

A **wormhole** is not possible with building blocks only, as it needs two malicious motes with a private link between them.

**Sniffing** and **traffic analysis** are passive: there is nothing to alter in RPL. The packet captures of the simulations already allow studying them.

**Increased rank** and **routing table falsification** were tried but had little effect in networks of 14 sensors. With the first one, the other motes simply avoid the malicious one, which generates about 50% more DAO messages but no loss. With the second one, at least 94% of the replies from the root still arrived.

These attacks are in grey in the [taxonomy](#attacks) above. The [academic report](../report.pdf) describes its categories.
