The malicious mote repeats the routing information of its neighbors, so that other motes believe that these are near. This attack is also called *neighbor attack*.

## How It Works

**Category**: Topology | Sub-optimization

**Targeted in RPL**: the **neighbor table** and the **rank** of the neighbors, learned from their **DIO** messages, which determine the **preferred parent**

![Schematic of the attack: routing information replay](../img/attack-replay-dio.svg)

A mote discovers its neighbors with their DIO messages, which contain their rank. It then chooses the best one as its parent.

The malicious mote sends again each multicast DIO that it receives, without changing it. The motes in its range then believe that the original sender is a neighbor, even if it is too far. They associate its address with the radio link of the malicious mote, so what they send to this neighbor goes to the malicious mote.

The ranks that the motes know thus do not match the real network anymore: they choose wrong parents, keep changing them and create loops, in which messages are lost.

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=replay-dio mtype_root=echo mtype_sensor=echo
```

## Building Block

```json
"replay-dio": {
  "rpl-icmp6.c": ["LOG_INFO(\"Received a DIO from \");", "if(uip_is_addr_mcast(&UIP_IP_BUF->destipaddr)) { linkaddr_t sender; linkaddr_copy(&sender, packetbuf_addr(PACKETBUF_ADDR_SENDER)); tcpip_output(NULL); packetbuf_set_addr(PACKETBUF_ADDR_SENDER, &sender); } LOG_INFO(\"Received a DIO from \");"]
}
```

- The replaced line is at the beginning of `dio_input`, before the message is processed.
- `tcpip_output` sends the message as is. The address of its sender is then restored, as the malicious mote also processes the message.

## Effect

The table shows the ratio of the messages that the root receives, in two networks of 14 sensors and a malicious one, 40 meters apart from each other. In the grid (4 x 4), the malicious mote is next to the corner of the root. In the corridor (2 x 8), it is 2 hops away from the root.

**Network** | **Without the attack** | **With `replay-dio`** | **Range**
--- | --- | --- | ---
grid | 100% | 82% | 68 to 92%
corridor | 100% | 77% | 68 to 93%

*(averages of 3 simulations of 150 seconds ; without the attack, the malicious mote behaves normally)*

The effect varies a lot, as it depends on whether loops appear.

## Detection

The DIO messages are repeated with their original IPv6 address, but with the link-layer address of the malicious mote. Count the IPv6 addresses that each mote uses:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code <= 1" \
    -T fields -e wpan.src64 -e ipv6.src | sort -u | cut -f1 | uniq -c
      [...]
      1 c1:0c:00:00:00:00:00:0e
      4 c1:0c:00:00:00:00:00:0f
```

A legitimate mote uses a single one. An attacker that also forges the link-layer address would not be detected this way.

## Reference

- [Enhancing Routing Security in IoT: Performance Evaluation of RPL's Secure Mode under Attacks](https://arxiv.org/pdf/2004.07815)
