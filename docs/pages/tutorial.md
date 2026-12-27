This tutorial makes an attack from scratch: the **blackhole**, in which the malicious mote drops the messages that it should forward. It takes about 15 minutes.

You need the framework [installed](install.md), and its folder for editing a file.

!!! info "Already in the framework"

    The result is available as the `drop-messages` building block (see [*Blackhole*](attacks/blackhole.md)). This tutorial makes it again under another name, `my-drop`, for showing the whole process.

-----

## 1. Decompose the Attack

A blackhole needs two things:

1. **Attract the traffic**, otherwise there is nothing to drop. The [`decreased-rank`](attacks/decreased-rank.md) building block already does this.
2. **Drop the messages** of the other motes. This is what we have to make.

The malicious mote must still send its own RPL messages. Otherwise, it would leave the network and attract nobody.

-----

## 2. Find the Code

In RPL Classic, the function `rpl_ext_header_update` of `rpl-ext-header.c` is called for each packet to be sent. If it returns 0, the packet is dropped. Here is its end, for motes that are not the root ([source](https://github.com/contiki-ng/contiki-ng/blob/2db883f21c65a2e695bf632bbfbbb9582248d799/os/net/routing/rpl-classic/rpl-ext-header.c#L811-L824)):

```c
    if(uip_ds6_is_my_addr(&UIP_IP_BUF->srcipaddr)
       && UIP_IP_BUF->ttl == uip_ds6_if.cur_hop_limit) {
      /* [...] */
      return insert_hbh_header(default_instance);
    } else {
      /* Update HBH option at forwarders. */
      return update_hbh_header();
    }
```

The first branch is for the packets of the mote itself, and the second one for those that it **forwards**: this is the place. The RPL messages are not affected, as the function returns earlier for the packets sent to direct neighbors.

-----

## 3. Write the Building Block

Add this to `templates/building-blocks.json`, after a comma following the last building block:

```json
"my-drop": {
  "rpl-ext-header.c": ["/* Update HBH option at forwarders. */", "return 0;"]
}
```

The comment appears only once in the file, so it is a good target: replacing it adds our line right before the original one.

With Docker, leave the console and build the image again:

```shell-session
rpl-attacks$ make build
rpl-attacks$ make console
```

-----

## 4. Prepare the Experiments

For knowing what each part does, compare three experiments on the same network. Save this as `blackhole.json` in your experiments folder (default: `~/Experiments`):

```json
{
  "BASE": {
    "simulation": {
      "number-motes": 12,
      "duration": 180,
      "root": "echo",
      "sensor": "echo"
    }
  },
  "attract": {
    "malicious": {"building-blocks": ["decreased-rank"]}
  },
  "drop": {
    "malicious": {"building-blocks": ["my-drop"]}
  },
  "blackhole": {
    "malicious": {"building-blocks": ["decreased-rank", "my-drop"]}
  }
}
```

The `echo` sensors regularly send a message to the root, which is needed for measuring the effect on the traffic.

-----

## 5. Run

```shell-session
user@host:rpl-attacks>> make_all blackhole
user@host:rpl-attacks>> wait
user@host:rpl-attacks>> run_all blackhole
user@host:rpl-attacks>> wait
```

If a line of the building block does not match the source code, `make_all` fails and shows it.

-----

## 6. Check the Results

Open the `report.pdf` of each experiment. Your network is different, as it is generated at random, but here is what we got.

**Without any attack**, motes 4 and 12 reach the root (0) through motes 3 and 7:

![DODAG without the attack](img/tutorial-reference-dodag.png)

**`attract`**: motes 4 and 12 now go through the malicious mote (13), but all the messages arrive:

DODAG | Application
:---:|:---:
![DODAG with the decreased rank](img/tutorial-attract-dodag.png) | ![Delivery ratio with the decreased rank](img/tutorial-attract-application.png)

**`drop`**: nothing changes, as no mote chose the malicious mote as its parent. All the messages arrive.

**`blackhole`**: the DODAG is the same as in `attract`, but the root does not receive anything from motes 4 and 12 anymore:

DODAG | Application
:---:|:---:
![DODAG with the blackhole](img/tutorial-blackhole-dodag.png) | ![Delivery ratio with the blackhole](img/tutorial-blackhole-application.png)

The DODAG alone does not reveal the attack: the malicious mote still looks like a good parent.

!!! tip "No difference in your results ?"

    The malicious mote probably attracted nobody. See [*The attack has no visible effect*](troubleshooting.md#the-attack-has-no-visible-effect).

-----

## Going Further

- **Drop only some messages** (selective forwarding), which is harder to notice. Several lines of a file can be replaced at once:

    ```json
    "selective-forwarding": {
      "rpl-ext-header.c": [
        ["#include \"net/packetbuf.h\"", "#include \"net/packetbuf.h\"\n#include \"lib/random.h\""],
        ["/* Update HBH option at forwarders. */", "if(random_rand() % 2 == 0) { return 0; }"]
      ]
    }
    ```

    It still needs `decreased-rank` for attracting the traffic, like the blackhole.

- **Use several malicious motes** with `"number-malicious-motes": 3`.
- **Upload the malicious mote** to a real device with the [`build`](commands.md#build) command.
- **Share your attack** with a [Pull Request](contributing.md).
