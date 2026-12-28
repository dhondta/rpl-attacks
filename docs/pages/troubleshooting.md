This section lists common problems and questions. If yours is not here, see [*Reporting issues*](contributing.md#reporting-issues).

-----

## Installation

### The experiments belong to root

Docker creates the experiments folder as root if it does not exist. `make console` avoids this. For an existing folder:

```shell-session
$ sudo chown -R $(id -u):$(id -g) ~/Experiments
```

Do not use `sudo make`, which could use the home folder of root. The `Makefile` already uses `sudo` for Docker if needed.

### Cooja's window does not open with Docker

The container needs access to the display: use `make gui` instead of `make console`. This requires a Linux host with X11 or XWayland.

### `Contiki-NG not found at '[...]'`

Without Docker, Contiki-NG is expected in `~/contiki-ng`. Set another folder with the [`config`](commands.md#maintenance) command.

### The `update` command or `git pull` fails

The main branch was renamed from `master` to `main` in December 2026. In a clone made before:

```shell-session
rpl-attacks$ git branch -m master main
rpl-attacks$ git fetch origin
rpl-attacks$ git branch -u origin/main main
```

-----

## Making Experiments

### `'[...]' not found in [...]/rpl-[...].c`

A line of a building block does not exist in this version of RPL Classic. Check it against the source code, including the spaces. Building blocks made for Contiki OS often need a change.

### `Parameter [...] does not exist (removed)`

This is only a warning, but the building block is **not applied**: check its name. With Docker, run `make build` after changing `templates/building-blocks.json`.

### `Building blocks '[...]' and '[...]' cannot be combined`

Both change the same line or the same constant in different ways, so only one of them could work. Remove one, or make a [single building block](building-blocks.md#altering-code) that does what you need.

### `Command 'make sensor.z1 [...]' failed`

The mote does not compile. The error of the compiler is just above ; the line `fatal: not a git repository` can be ignored. The firmware can also be too large, especially for `sky`: simplify the mote or use `z1`.

### `A task is still pending`

A background task is using this experiment. Use `status` for seeing it, `wait` for waiting until it ends or `kill` for stopping it.

### `The console is already running in another terminal`

Only one console can be open per experiments folder. Close the other one ; its PID is in the message.

-----

## Results

### The attack has no visible effect

- **Position**: the malicious mote only affects its neighbors, and attracts traffic only if some motes are out of the range of the root. Open the experiment with the `cooja` command and move the malicious mote, save the simulation, then run the experiment again. You can also use [several malicious motes](commands.md#options-of-make) or more sensors.
- **Duration**: the network needs time to settle. Use at least 120 seconds.
- **Building block**: check that `blocks` in `simulation.conf` lists your building block.

### The pictures are missing in the report

The report is complete only after the `run` command. If `run` failed, the end of Cooja's output is in the console.

### There is no delivery ratio in the report

The motes must exchange messages: use `mtype_root=echo mtype_sensor=echo`, or [make your own motes](campaigns.md#custom-motes) log these.

### Replies are lost without any attack

A mote can only have routes through a limited number of direct children. If more motes are next to the root, it has no route to the others, nor to the motes behind them. The messages to the root are not affected.

The limit is **13 direct children**. With the `z1`, it decreases from about 20 sensors, down to 5 with 30 sensors, as the memory is needed for the routes. For avoiding this, use fewer motes or spread them over a larger area, so that fewer of them are in the range of the root.

### No message is sent with many motes

With the `z1`, more than about 30 sensors do not fit in the 8 KB of RAM, even if the motes compile. `data/serial.log` then contains `[ERR : Stack     ] Check failed`. Use fewer motes, or the `sky`, which has 10 KB of RAM.

### `pcap.csv` contains `Tshark is not installed !`

Install TShark and run the experiment again. The capture itself, `data/output.pcap`, does not need it.

### My results are different each time

The network is generated at random by `make`. For comparing attacks, use a [campaign](campaigns.md) with a **BASE** block, so that the experiments have the same network. Some differences remain, as each simulation has its own random seed: a mote with several good parents can choose another one.

-----

## Frequent Questions

### Where is the C code of the attacks ?

There is no C file per attack. Building blocks modify a temporary copy of RPL when the malicious mote is compiled. See [*Attacks*](attacks/index.md) for the modifications, and the [tutorial](tutorial.md) for making your own.

### Can the framework detect attacks ?

No, but it gives the data for testing a detection method. See [*Detecting attacks*](attacks/index.md#detecting-attacks).

### Can I use Contiki OS 3.0 ?

No, the framework relies on Contiki-NG since December 2026. See [*Installation*](install.md#installation-without-docker) for the migration.

### How to learn Cooja and Contiki-NG ?

Start with [*Running Contiki-NG in Cooja*](https://docs.contiki-ng.org/en/develop/doc/tutorials/Running-Contiki-NG-in-Cooja.html) and the [other tutorials](https://docs.contiki-ng.org/en/develop/doc/tutorials/index.html) of Contiki-NG.
