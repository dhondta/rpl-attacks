# Attacks

The framework comes with four attacks. Each one relies on [building blocks](../building-blocks.md), that is, small modifications of RPL Classic for the malicious motes.

**Attack** | **Building block** | **Target** | **Main effect**
--- | --- | --- | ---
[Hello flood](hello-flood.md) | `hello-flood` | resources | the neighbors receive and send much more messages
[Version number](version-number.md) | `increased-version` | resources and topology | the whole network rebuilds its routes again and again
[Decreased rank](decreased-rank.md) | `decreased-rank` | topology and traffic | the traffic goes through the malicious mote
[Blackhole](blackhole.md) | `decreased-rank` and `drop-messages` | traffic | the messages that go through the malicious mote are lost

For running one of them:

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=hello-flood mtype_root=echo mtype_sensor=echo
user@host:rpl-attacks>> run my-simulation
```

With the `echo` motes, the report also shows the impact on the messages of an application.

## Combining Attacks

Attacks can be combined, e.g. `blocks=hello-flood,decreased-rank`, provided that they do not alter the same file of RPL. In particular, `increased-version` and `decreased-rank` cannot be combined (see [*Building Blocks*](../building-blocks.md#altering-code)).

Several motes can perform the attack at the same time with `n_malicious` (see [*Commands*](../commands.md#options-of-make)).

## Detecting Attacks

The framework does not detect attacks but gives the data for testing a detection method: each experiment has a packet capture **with** and **without** the attack, in `data/output.pcap`. The page of each attack shows a simple indicator with [TShark](https://www.wireshark.org/docs/man-pages/tshark.html). In its output, the motes are identified by the end of their address, in hexadecimal: mote 11 is `c1:0c:00:00:00:00:00:0b` with `z1` motes.

These indicators rely on a capture of the whole network, which a real mote does not have.

## Other Attacks

- **Selective forwarding**: a variant of the blackhole that only drops some of the messages. The [tutorial](../tutorial.md#going-further) shows how to make it.
- **Wormhole**: not possible with building blocks only, as it needs two malicious motes with a private link between them.

See the [academic report](../report.pdf) for a taxonomy of the attacks against RPL.
