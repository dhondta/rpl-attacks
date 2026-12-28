This section details how to build new building blocks for making attacks (by defining the building blocks to be used in the simulations).

!!! info "New building blocks"
    
    Do not hesitate to submit your new building blocks via a Pull Request for integration in *RPL Attacks Framework* !

-----

## Basics

Building blocks are made in the JSON file located at `[RPL_ATTACKS_FRAMEWORK]/templates/building-blocks.json`.

The sample JSON provided in `[RPL_ATTACKS_FRAMEWORK]/templates/experiments.json` is already documented but some principles should be kept in mind, especially the "*levels of complexity*" that should be considered to get a building block work.

* The building blocks are only applicable to **malicious motes** (`malicious-root.c` and `malicious-sensor.c` source files are in `[RPL_ATTACKS_FRAMEWORK]/templates/experiment/motes/` ; these define the application of the mote, not the attack).
* Always keep in mind that Contiki-NG is a build system, thus relying on C code and Makefile's. When writing a mote and altering its working at the RPL-level, some settings can be made directly in the mote's C file but some settings/changes can also be made directly in the Contiki sources themselves. Hence, there are several ways to create building blocks such that malicious motes can be built with different features.

!!! warning "Contiki-NG code change"
        
    Both altering a mote file or altering Contiki-NG are possible in an automated way with this framework. The code is only changed in a temporary copy of Contiki-NG that is made in the experiment's folder and removed after the motes are compiled ; your Contiki-NG folder is never modified.

!!! info "RPL Classic"
    
    Contiki-NG has two implementations of RPL. The framework uses [RPL Classic](https://github.com/contiki-ng/contiki-ng/tree/develop/os/net/routing/rpl-classic), which comes from Contiki OS, and not RPL Lite, the default one.

**RPL-related RFC References**: 6206, 6550

-----

## Tuning

### Altering Constants

This is about altering **RPL configuration constants** and therefore, if choosing this way to make a building block, the altered constant **MUST** start with `RPL_CONF_...` like in the example below.

```json
"...": {
 "RPL_CONF_DIO_INTERVAL_MIN": 1
}
```

Configurable constants can be found in `~/contiki-ng/os/net/routing/rpl-classic/rpl-conf.h` :

**Constant** | **Default Value** | **Description**
--- | --- | ---
`RPL_CONF_STATS` | `0` | Enable RPL statistics
`RPL_CONF_DAG_MC` | `0` | DAG Metric Container Object Type
`RPL_CONF_DEFAULT_INSTANCE` | `0x1e` | DAG instance in which the WSN should participate by default
`RPL_CONF_LEAF_ONLY` | `0` | Indicates if the mote must stay as a leaf or not
`RPL_CONF_MAX_INSTANCES` | `1` | Maximum of concurrent RPL instances
`RPL_CONF_MAX_DAG_PER_INSTANCE` | `2` | Maximum number of DAGs within an instance
`RPL_CONF_DAO_SPECIFY_DAG` | `1` | Default DAG that should be advertised in DAO messages (depends on `RPL_MAX_DAG_PER_INSTANCE`)
`RPL_CONF_DEFAULT_ROUTE_INFINITE_LIFETIME` | `1` | RPL Default route lifetime
`RPL_CONF_DIO_INTERVAL_MIN` | `12` | DIO interval (n) ; 2^n ms
`RPL_CONF_DIO_INTERVAL_DOUBLINGS` | `8` | Maximum amount of timer doublings (default gives 2^(12+8) ms = 1048.576 s)
`RPL_CONF_DIO_REDUNDANCY` | `10` | DIO redundancy
`RPL_CONF_DEFAULT_LIFETIME_UNIT` | `60` | Granularity of time used in RPL lifetime value in seconds
`RPL_CONF_DEFAULT_LIFETIME` | `30` | Default route lifetime as a multiple of the lifetime unit
`RPL_CONF_PREFERENCE` | `0` | DAG preference field
`RPL_CONF_WITH_PROBING` | `1` | Enable RPL probing
`RPL_CONF_PROBING_INTERVAL` | `60 * CLOCK_SECOND` | RPL probing interval
`RPL_CONF_OF_OCP` | `RPL_OCP_MRHOF` | Objective Code Point of the Objective Function to be used (`RPL_CONF_SUPPORTED_OFS` must include it)
`RPL_CONF_DIS_INTERVAL` | `60` | Interval between DIS messages in seconds, as long as the mote did not join a DAG
`RPL_CONF_DIS_START_DELAY` | `5` | Delay before the first DIS message in seconds
`RPL_CONF_PROBING_SELECT_FUNC` | `get_probing_target` (see `rpl-timers.c`) | Function used to select the next parent to be probed
`RPL_CONF_PROBING_SEND_FUNC` | With DIO | Function used to send RPL probes (with DIO or DIS)
`RPL_CONF_PROBING_DELAY_FUNC` | `get_probing_delay` (see `rpl-timers.c`) | Function used to calculate next RPL probing interval

These constants are set in the `project-conf.h` file of the malicious mote, thus they apply to its whole firmware, including the RPL library.

!!! warning "Constants that the root decides"

    When a mote joins a DODAG, it takes the parameters of the DIO that it received: DIO interval, doublings and redundancy, and lifetime of the routes. Hence, changing the related constants has no effect on a malicious *sensor* once it joined ; alter the code instead.

### Altering Code

Another way to tune a mote is to perform a **line replacement**, like in the example below. Just use the targeted file as the key and a tuple with the old and the new line.

```json
"...": {
 "rpl-icmp6.c": ["dag->version;", "dag->version++;"]
}
```

If you want to **replace several lines for a same source file**, use a list, like in the example below.

```json
"...": {
 "rpl-private.h": [
    ["#define RPL_MAX_RANKINC             (7 * RPL_MIN_HOPRANKINC)", "#define RPL_MAX_RANKINC 0"],
    ["#define RPL_INFINITE_RANK                   0xffff", "#define RPL_INFINITE_RANK 256"]
  ]
}
```

If you want to **remove a line**, use `null` as the new line, like in the example below.

```json
"...": {
 "rpl-timers.c": ["rpl_recalculate_ranks();", null]
}
```

The possible keys are:

- `rpl.c`
- `rpl.h`
- `rpl-conf.h`
- `rpl-dag.c`
- `rpl-dag-root.c`
- `rpl-dag-root.h`
- `rpl-ext-header.c`
- `rpl-icmp6.c`
- `rpl-mrhof.c`
- `rpl-nbr-policy.c`
- `rpl-nbr-policy.h`
- `rpl-of0.c`
- `rpl-private.h`
- `rpl-timers.c`

!!! tip "Line replacement based on regex"

    If it is not found as is in the file, the line to be replaced (in the example above: `"dag->version;"`) could be a regular expression.
    
    Beware that if the line to be replaced appears several times, it will be replaced for each found instance. If it is not found at all, making the experiment fails.

!!! warning "Combining building blocks"

    An experiment can use several building blocks, including if these alter the same file, like `increased-version` and `decreased-rank`. However, two building blocks cannot replace the same line or set the same constant in different ways, like `drop-messages` and `selective-forwarding`: making the experiment then fails and names both.

-----

## Using Another RPL Library

For larger changes, use a modified copy of the RPL library instead of building blocks:

**1. Copy** `~/contiki-ng/os/net/routing/rpl-classic` and modify it.

**2. Give its path** with the `ext_lib` option of the `make` command, or with the `external-library` field in the `malicious` section of a campaign:

```shell-session
user@host:rpl-attacks>> make my-simulation ext_lib=/home/user/Experiments/my-rpl
```

Only the malicious motes use it. With Docker, put the copy in your experiments folder ; its path is then `/home/user/Experiments/[folder]`, as in this example. Contiki-NG is in `/home/user/contiki-ng` inside the container.

-----

## Creation Process

Building blocks will often contain a mix of several ways to alter the code.

Creating a building block can always be processed according to the following process:

![Building-block Creation Process](img/bb-creation-process.png)

The starting point is the **attack** you want to implement. This could be either a new or an existing attack.

The ending point is then the new **building block**, that is, the key-value pair to be added to the `building-blocks.json`.

**1. Decompose**

Decompose your attack according to RPL Classic, that is, identifying where the attack should impact the workflow of the particular implementation of RPL in Contiki.

**2. Identify**

Identify the constants to be tuned (see [*Altering Constants*](#altering-constants)) and the lines of code to be replaced (see [*Altering Code*](#altering-code)).

**3. Write**

Write the building block in the JSON format like the [existing attacks](attacks/index.md).

**4. Test**

Test your new building block by running multiple simulations and reviewing the results to determine if it provides what is expected.

-----

## Real Examples

The page of each attack explains its building block:

- [Hello flood](attacks/hello-flood.md): constants and code
- [Version number](attacks/version-number.md): code
- [Decreased rank](attacks/decreased-rank.md): code
- [Blackhole](attacks/blackhole.md): code, combined with the decreased rank
- [Selective forwarding](attacks/selective-forwarding.md): several lines of code, combined with the decreased rank
- [DIO suppression](attacks/dio-suppression.md): several lines of code, with a new function and its timer
- [Fake routes](attacks/fake-routes.md): code
- [Inconsistency](attacks/inconsistency.md): code, combined with the decreased rank
- [DAO flood](attacks/dao-flood.md): code
- [DAO induction](attacks/dao-induction.md): code in two files, combined with the decreased rank
- [DAO dropping](attacks/drop-dao.md): code
- [Local repair](attacks/local-repair.md): code, combined with the decreased rank
- [Worst parent](attacks/worst-parent.md): code, in the objective function
- [DAO inconsistency](attacks/dao-inconsistency.md): code
- [Routing information replay](attacks/replay-dio.md): code
- [Sybil](attacks/sybil.md): code

The [tutorial](tutorial.md) goes through the whole process, with the blackhole as an example.
