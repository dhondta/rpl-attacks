This section explains each command included in the console of the framework.

Commands are used by typing **``python3 main.py [command here]``** (e.g. ``python3 main.py run hello-flood``) or in the framework's console (e.g. ``run hello-flood``). With Docker, replace ``python3 main.py [command here]`` with ``make run CMD="[command here]"`` (e.g. ``make run CMD="run hello-flood"``) ; see [*Installation*](install.md#docker).

Arguments are separated by spaces ; options are given as ``name=value``. Use quotes for values with spaces, e.g. ``make my-simulation title="My simulation"``. A command run with ``python3 main.py`` exits with a non-zero code if it fails. ``python3 main.py --help`` displays the general options.

-----

## Console

In the console, `make`, `remake` and `run` are executed in background, each in its own process, including when started by `make_all`, `remake_all` and `run_all`. At most 4 tasks run at the same time (fewer with less than 8 CPU cores) ; this can be changed with ``python3 main.py --jobs [number]``. The bottom line of the console shows the running tasks.

`TAB` completes commands, names, options and their values. The history is kept between sessions (`Up` and `Ctrl+R`). `Ctrl+C` clears the line or interrupts the current command, `Ctrl+D` exits. Only one console can be open per experiments folder.

**Command** | **Description**
--- | ---
`help [command]` | display the list of commands, or the help of the given one
`status` | show the status of the background tasks
`wait` | wait for the background tasks to finish
`kill [task]` | kill a background task, with the processes it started ; `task` is its name as displayed by `status` (e.g. `hello-flood[run]`), or `all`
`loglevel [level]` | change the log level: `debug`, `info`, `warning` or `error` [default: `info`]
`history` | display the last commands
`clear` | clear the screen
`exit` | exit the console

Commands can also be read from a script, with one command per line. The exit code is non-zero if a command or a task failed.

```shell-session
rpl-attacks$ cat script.txt
make_all my-campaign
wait
run_all my-campaign
rpl-attacks$ python3 main.py < script.txt
```

With Docker, use `make console < script.txt`.

-----

## Simulation

**Command** | **Description**
--- | ---
`make [name] [option=value ...]` | create a simulation: generate the network and compile the motes, with the [options](#options-of-make) below
`run [name]` | execute the simulation without, then with the malicious motes, and make the [results](report.md#results) and the PDF report
`remake [name]` | compile the malicious mote again, e.g. after a change to its building blocks ; the network and the other motes are unchanged
`cooja [name] [with-malicious-mote]` | open the simulation in Cooja, with or without the malicious motes [default: `true`]
`report [name] [theme]` | make the PDF report again from `report.md` ; `theme` is the path to a CSS file, or the name of one from `templates/report`
`clean [name]` | remove the simulation

With Docker, `cooja` requires access to the display: use `make gui` instead of `make console`, or `make gui CMD="cooja my-simulation"`.

### Options of `make`

For instance:

```shell-session
user@host:rpl-attacks>> make my-simulation n=15 duration=300 blocks=hello-flood,increased-version
```

**Option** | **Description** | **Default**
--- | --- | ---
`n` | number of sensors, without the root and the malicious motes | `10`
`duration` | duration of the simulation in seconds | `600`
`target` | platform of the motes: `z1` or `sky` | `z1`
`mtype_root` | type of the root: `dummy`, `echo` or [your own](campaigns.md#custom-motes) | `dummy`
`mtype_sensor` | type of the sensors: `dummy`, `echo` or [your own](campaigns.md#custom-motes) | `dummy`
`debug` | log the debug messages of RPL (not available with `sky`) | `true`
`energest` | measure the [CPU and low-power time](report.md#cpu-time) of the motes | `false`
**Attack** |  | 
`blocks` | comma-separated list of [building blocks](building-blocks.md) | none
`n_malicious` | number of malicious motes | `1`
`mtype_malicious` | type of the malicious motes: `sensor` or `root` (see the [rogue root](attacks/rogue-root.md)) | `sensor`
`malicious_target` | platform of the malicious motes | same as `target`
`ext_lib` | path to [another RPL library](building-blocks.md#using-another-rpl-library) for the malicious motes | none
**Network** |  | 
`area_side` | side of the square area | `200`
`min_range` | minimum distance from the root | `20`
`tx_range` | transmission range | `50`
`int_range` | interference range | twice `tx_range`
`wsn_gen_algo` | algorithm that places the motes: `quadrants` or `grid` | `quadrants`
**Description** |  | 
`title` | title, between quotes if it has spaces | `Default title`
`goal` | goal, displayed in the *Notes* window of Cooja | empty
`notes` | notes, displayed after the goal | empty

-----

## Campaign

These commands take the name of a [campaign](campaigns.md), that is, of its JSON file.

**Command** | **Description**
--- | ---
`prepare [campaign]` | create the JSON file of a campaign from the template `templates/experiments.json`
`make_all [campaign]` | create the simulations of the campaign ; **existing experiments with the same names are removed first**
`run_all [campaign]` | run the simulations of the campaign
`remake_all [campaign]` | compile the malicious motes of the campaign again
`clean_all [campaign]` | remove the experiments of the campaign ; the JSON file is kept
`drop [campaign]` | remove the JSON file of the campaign
`demo` | copy, make and run the campaign `examples/rpl-attacks.json`, with all the [attacks](attacks/index.md)

-----

## Build

**Command** | **Description**
--- | ---
`build [name]` | build the malicious mote of the simulation and upload it to a real device

With Docker, this requires access to the device, e.g. `make run CMD="build my-simulation" DEVICE=/dev/ttyUSB0`.

-----

## Maintenance

**Command** | **Description**
--- | ---
`config [contiki_folder] [experiments_folder]` | write the paths to Contiki-NG [default: `~/contiki-ng`] and to your experiments [default: `~/Experiments`] in `~/.rpl-attacks.conf`
`list [type]` | list the available `experiments`, `campaigns` or `wsn-generation-algorithms`
`setup` | build Cooja and create desktop shortcuts
`test` | test the framework
`update` | update the Git repositories of Contiki-NG and of the framework ; only fast-forward updates are made, so that local changes are never lost
`versions` | display the versions of Contiki-NG and of the framework

With Docker:

- `config` is not needed: set the experiments folder with `make console EXPERIMENTS=[folder]`.
- instead of `update`, use `git pull` then `make build`.
