This section shows how to use the framework for making simulations and campaigns of simulations.

-----

## First Simulation

**1. Open the console**

```shell-session
rpl-attacks$ make console         # with Docker
rpl-attacks$ python3 main.py      # without Docker
```

![RPL Attacks Framework console](img/rpl-attacks.png)

**2. Make a simulation** with an attack

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=hello-flood duration=120
```

This generates a network and compiles the motes in background. A message tells when it is done.

**3. Run it**

```shell-session
user@host:rpl-attacks>> run my-simulation
```

**4. Get the results** in your experiments folder (default: `~/Experiments`). Start with `my-simulation/report.pdf`, then see [*Reporting*](report.md#results) for the other files.

!!! tip "In the console"

    - `TAB` completes the commands, the experiments, the options and their values.
    - `status` shows the background tasks and `kill` stops one.
    - `help make` lists the options of a command, here `make`.

-----

## Campaign of Simulations

A campaign compares several attacks, on the same network or not.

**1. Create a campaign** from the template

```shell-session
user@host:rpl-attacks>> prepare sample-attacks
```

**2. Edit** `sample-attacks.json` in your experiments folder. See [*Campaigns*](campaigns.md) for its content.

**3. Make the simulations**

```shell-session
user@host:rpl-attacks>> make_all sample-attacks
```

!!! warning "Existing experiments"

    `make_all` first removes the experiments that have the same names as those of the campaign.

**4. Run the simulations** once these are made (`wait` waits for the background tasks)

```shell-session
user@host:rpl-attacks>> run_all sample-attacks
```

-----

## From the Command Line

Any command of the console can also be run directly:

- with Docker: `make run CMD="[command] [arguments]"`
- without Docker: `python3 main.py [command] [arguments]`

The examples of this documentation use the second form. With Docker, `python3 main.py prepare test-campaign` becomes `make run CMD="prepare test-campaign"`.

```shell-session
rpl-attacks$ python3 main.py prepare test-campaign
rpl-attacks$ python3 main.py make_all test-campaign
rpl-attacks$ python3 main.py run_all test-campaign
```

In this case, the simulations are processed one after the other. For processing these in parallel, use the console or a [script](commands.md#console).

-----

## Demonstration

This makes and runs the seventeen [attacks](attacks/index.md), on the same random network. In the console:

```shell-session
user@host:rpl-attacks>> demo
```

Or from the command line:

```shell-session
rpl-attacks$ make run CMD=demo         # with Docker
rpl-attacks$ python3 main.py demo      # without Docker
```

It takes about 20 minutes. Some attacks only have an effect if other motes choose the malicious one as their parent, which depends on the random network. If nothing changes, run the demonstration again: it removes the previous results and generates another network.
