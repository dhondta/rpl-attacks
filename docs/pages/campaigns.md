This section explains how to build a campaign of simulations. Hence, it details the possible parameters and how to use them for tuning the simulations.

-----

## Creation Process

**1. Prepare your JSON**

With the interactive console:
 
```shell-session
user@host:rpl-attacks>> make_all sample-attacks
```

Or from the command line:

```shell-session
rpl-attacks$ python3 main.py prepare test-campaign
```

When generating the campaign JSON, the framework will fill the docstrings at the beginning of the file with some useful information about available items, namely:

- Building-blocks
- Root mote types (the C files prefixed with `root-` in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`)
- Sensor mote types (the C files prefixed with `sensor-` in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`)
- Malicious mote types (the C files prefixed with `malicious-` in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`)


**2. Tune the JSON according to the following structure**

**With a common topology for all simulations**
 
```javascript
{
 "BASE": {
   "simulation": { 
     "[field]": [value],
     ...
   },
   "malicious": {
     "[field]": [value],
     ...
   }
 },
 "[experiment]": {
   "simulation": { 
     "[field]": [value],
     ...
   },
   "malicious": {
     "[field]": [value],
     ...
   }
 },
 [other experiment blocks]
}
```

**BASE**: (mandatory)
 
> **simulation**
>
>  **Field** | **Value**
>  --- | ---
>  `title` | string
>  `goal` | string
>  `notes` | string
>
>> Inside the simulation file (.CSC), the text in the SimulationNotes plugin will be generated with the following layout:
>>
>> `Goal: [goal]`
>> 
>> `[notes]`
>
>  **Field** | **Value**
>  --- | ---
>  `number-motes` | non-null positive integer (this is the number of non-root motes)
>  `target` | `z1` or `sky`, that is, the platforms that Cooja can emulate
>  `duration` | non-null positive integer, duration in seconds
>  `debug` | boolean, for printing debug messages of the RPL library (not available with `sky` because of its limited ROM)
>  `repeat` | non-null positive integer, number of simulation repetitions [NOT IMPLEMENTED YET]
>  `root` | string amongst the suffixes (that is, excluding `root-`) of C files in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`
>  `sensor` | string amongst the suffixes (that is, excluding `sensor-`) of C files in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`
>  `minimum-distance-from-root` | non-null positive integer determining the minimal distance *of the malicious motes* from the root
>  `transmission-range` | positive integer greater than or equal to `minimum-distance-from-root`
>  `interference-range` | positive integer greater than or equal to `transmission-range`
>  `area-square-side` | positive integer greater than or equal to `sqrt(2) * minimum-distance-from-root
>  `wsn-generation-algorithm` | string indicating the WSN topology generation algorithm to be used

> **malicious**: **NOT** present in **BASE**
>   (the experiments start after the **BASE** definition)


**[experiment]**: (mandatory)
 
> **simulation**
>
>> Here, the same parameters as for **simulation** in **BASE** can be entered. They override these of the **BASE** block.

> **malicious**
> 
>  **Field** | **Value**
>  --- | ---
>  `target` | `z1` or `sky`, that is, the platforms that Cooja can emulate
>  `type` | string amongst the suffixes (that is, excluding `malicious-`) of C files in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`
>  `building-blocks` | list of strings amongst the blocks defined in `[FRAMEWORK_FOLDER]/templates/building-blocks.json`
>  `external-library` | the path to a user-defined RPL library
>  `number-malicious-motes` | positive integer, not greater than `number-motes` [default: 1]
>
>> This means that the malicious mote can be compiled with a platform different than the rest of the WSN.
>
>> With several malicious motes, all of them have the same type, platform and building blocks. The sensors are divided in as many groups according to their direction from the root, and each malicious mote is placed in the middle of its group. Use the `cooja` command for moving them. In a campaign with a **BASE** block, experiments with a different number of malicious motes still share the positions of the root and the sensors, so that their results can be compared.


**With a specific topology for each simulation**
 
Same as for the structure with **BASE**, except that this block is not present and each experiment holds a **simulation** section with the same available parameters (if this section is not mentioned, default parameters are use

-----

## Custom Motes

The default motes (`dummy`) do not send anything on their own, while the `echo` sensors send a message every 15 seconds to the root, which replies. For using your own application instead:

**1. Write a C file** for Contiki-NG in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`, named `root-[name].c`, `sensor-[name].c` or `malicious-[name].c`. The easiest is to start from a copy of the `echo` motes. The root must create the DODAG with `NETSTACK_ROUTING.root_start()`.

**2. Select it by its name**, either in the JSON file (`root`, `sensor` or `type` field) or with the `make` command:

```shell-session
user@host:rpl-attacks>> make my-simulation mtype_root=echo mtype_sensor=my-application
```

With Docker, first run `make build` for including your file in the image.

**Limits**: a mote is made of a single C file and must fit in the memory of the target (`z1` or `sky`). The `Makefile` and `project-conf.h` are common to all the motes ; especially, TCP is disabled and no additional module of Contiki-NG is included (e.g. CoAP).

**Delivery ratio and latency**: these are computed if the motes log their messages like the `echo` ones, that is, with the following lines:

```c
/* in the sensor, before sending */
LOG_INFO("Client sending to ");
LOG_INFO_6ADDR(&root_ipaddr);
LOG_INFO_(" (msg: %s)\n", buf);

/* in the root, when receiving */
LOG_INFO("Server received: '%.*s' from ", datalen, (const char *)data);
LOG_INFO_6ADDR(sender_addr);
LOG_INFO_("\n");
```

Each message of a mote must be unique, e.g. with a sequence number. The latency is measured between these two lines, hence it includes a few milliseconds for printing them. Only the messages from the sensors to the root are considered, not the replies.

-----

## Examples

Example JSON for a campaign with a BASE simulation as a template for the other simulations (with the same topology) :

![RPL Attacks Framework console](img/json-base-simulations.png)

Example JSON for a campaign of heterogeneous simulations (with randomized topologies) :

![RPL Attacks Framework console](img/json-randomized-simulations.png)
