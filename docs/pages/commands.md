This section explains each command included in the console of the framework.

Commands are used by typing **``python3 main.py [command here]``** (e.g. ``python3 main.py run hello-flood``) or in the framework's console (e.g. ``run hello-flood``). With Docker, replace ``python3 main.py [command here]`` with ``make run CMD="[command here]"`` (e.g. ``make run CMD="run hello-flood"``) ; see [*Installation*](install.md#docker).

Arguments are separated by spaces ; options are given as ``name=value``. Use quotes for values with spaces, e.g. ``make my-simulation title="My simulation"``. A command run with ``python3 main.py`` exits with a non-zero code if it fails. ``python3 main.py --help`` displays the general options.

## Console

In the console, `make`, `remake` and `run` are executed in background, each in its own process, including when started by `make_all`, `remake_all` and `run_all`. At most 4 tasks run at the same time (fewer with less than 8 CPU cores) ; this can be changed with ``python3 main.py --jobs [number]``. The bottom line of the console shows the running tasks.

`TAB` completes commands, names, options and their values. The history is kept between sessions (`Up` and `Ctrl+R`). `Ctrl+C` clears the line or interrupts the current command, `Ctrl+D` exits. Only one console can be open per experiments folder.

- **`help`**`[command]`

> This will display the list of commands or the help of the given one.

- **`status`**

> This will show the status of the background tasks.

- **`wait`**

> This will wait for the background tasks to finish.

- **`kill`**`task`

> This will kill a background task, with the processes it started.
>
>  `task`: name of the task as displayed by `status` (e.g. `hello-flood[run]`), or `all`

- **`loglevel`**`[level]`

> This will change the log level.
>
>  `level`: `debug`, `info`, `warning` or `error` [default: info]

- **`history`**, **`clear`**, **`exit`**

> These will display the last commands, clear the screen and exit the console.

Commands can also be read from a script, with one command per line. The exit code is non-zero if a command or a task failed.

```shell-session
rpl-attacks$ cat script.txt
make_all my-campaign
wait
run_all my-campaign
rpl-attacks$ python3 main.py < script.txt
```

With Docker, use `make console < script.txt`.

## Maintenance

- **`config`**`[contiki_folder] [experiments_folder]`

> This will create a configuration file with the given parameters at `~/.rpl-attacks.conf`.
>
>  `contiki_folder`: path to Contiki-NG installation [default: ~/contiki-ng]
>
>  `experiments_folder`: path to your experiments [default: Experiments]
>
> With Docker, this is not needed: set the experiments folder with `make console EXPERIMENTS=[folder]`.

- **`list`**`type-of-item`

> This will list all existing items of the specified type from the experiment folder.
>
>  `type-of-item`: `experiments`, `campaigns` or `wsn-generation-algorithms`

- **`setup`**

> This will build Cooja and create desktop shortcuts.

- **`test`**

> This will test the framework.

- **`update`**

> This will attempt to update Git repositories of Contiki-NG and RPL Attacks Framework. Only fast-forward updates of the current branches are made, so that local changes are never lost. With Docker, use `git pull` then `make build` instead.

- **`versions`**

> This will display the versions of Contiki-NG and RPL Attacks Framework.


## Simulation

- **`clean`**`name`

> This will clean the simulation directory named 'name'.

- **`cooja`**`name [with-malicious-mote]`

> This will open Cooja and load simulation named 'name' in its version with or without the malicious mote.
>
>  `with-malicious-mote`: flag for starting the simulation with/without the malicious mote [default: true]
>
> With Docker, this requires access to the display: use `make gui` instead of `make console`, or `make gui CMD="cooja my-simulation"`.

- **`make`**`name [option=value ...]`

> This will create a simulation named 'name' with specified options and also build all firmwares from ``root.c``, ``sensor.c`` and ``malicious.c`` templates with the specified target mote type. This can alternatively make the malicious mote with an external library by providing its path. E.g. ``make my-simulation n=15 duration=300 blocks=hello-flood,increased-version``.
>
>  `n`: number of sensors (excluding the root and malicious motes)
>
>  `n_malicious`: number of malicious motes [default: 1]
>
>  `duration`: simulation duration in seconds
>
>  `title`: simulation title (between quotes if it has spaces)
>
>  `goal`: simulation goal (displayed in the Notes pane)
>
>  `notes`: simulation notes (appended behind the goal in the Notes pane)
>
>  `debug`: log the debug messages of RPL
>
>  `min_range`: minimum distance from the root
>
>  `tx_range`: transmission range
>
>  `int_range`: interference range
>
>  `area_side`: side of the square area of the WSN
>
>  `wsn_gen_algo`: WSN topology generation algorithm
>
>  `mtype_root`: root mote type
>
>  `mtype_sensor`: sensor mote type
>
>  `mtype_malicious`: malicious mote type
>
>  `target`: platform of the motes
>
>  `malicious_target`: platform of the malicious mote [default: same as `target`]
>
>  `blocks`: comma-separated list of [building blocks](building-blocks.md)
>
>  `ext_lib`: external RPL library for the malicious mote

- **`remake`**`name`

> This will compile the malicious mote of the simulation named 'name' again, e.g. after a change to its building blocks. The network and the other motes are unchanged.

- **`report`**`name [theme]`

> This will make a PDF report from the `report.md` template contained in an experiment.
>
>  `theme`: CSS file for generating the PDF report (with Weasyprint) ; this can be an absolute path or one of the CSS files available in the templates folder in the `report` subfolder.

- **`run`**`name`

> This will execute the given simulation, parse log files, generate the results and finally generate a PDF report based on the default CSS theme (GitHub).


## Campaign

- **`clean_all`**`simulation-campaign-json-file`

> This will remove the experiments of a campaign. The JSON file is kept.

- **`demo`**

> This will process (copy, `make_all` then `run_all`) the campaign file named 'rpl-attacks.json' contained in the 'examples' folder of the framework.

- **`drop`**`simulation-campaign-json-file`

> This will remove the campaign file named 'simulation-campaign-json-file'.

- **`make_all`**`simulation-campaign-json-file`

> This will generate a campaign of simulations from a JSON file. The existing experiments with the same names are removed first.

- **`prepare`**`simulation-campaign-json-file`

> This will generate a campaign JSON file from the template located at `./templates/experiments.json`.

- **`remake_all`**`simulation-campaign-json-file`

> This will re-generate malicious motes for a campaign of simulations from the selected malicious mote template (which can then be modified to refine only the malicious mote without re-generating the entire campaign).

- **`run_all`**`simulation-campaign-json-file`

> This will run the entire simulation campaign.


## Build

- **`build`**`name`

> This will build the malicious mote from the simulation directory named 'name' and upload it to the target hardware.
>
> With Docker, this requires access to the device, e.g. `make run CMD="build my-simulation" DEVICE=/dev/ttyUSB0`.

