This section explains how to build a campaign of simulations. Hence, it details the possible parameters and how to use them for tuning the simulations.

-----

## Creation Process

**1. Prepare your JSON**

With the interactive console:
 
```shell-session
user@host:rpl-attacks>> prepare test-campaign
```

Or from the command line:

```shell-session
rpl-attacks$ python3 main.py prepare test-campaign
```

This creates `test-campaign.json` in your experiments folder. It starts with a comment listing the available items, namely:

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

Comments (`//` and `/* */`) are allowed. All the fields are optional.

**BASE**: the network and the parameters shared by all the experiments
 
> **simulation**
>
>  **Field** | **Value**
>  --- | ---
>  `title` | string
>  `goal` | string [default: empty]
>  `notes` | string [default: empty]
>
>> In Cooja, the *Notes* window shows these with the following layout:
>>
>> `Goal: [goal]`
>> 
>> `[notes]`
>
>  **Field** | **Value**
>  --- | ---
>  `number-motes` | positive integer, number of sensors, that is, without the root and the malicious motes [default: 10]
>  `target` | `z1` or `sky`, that is, the platforms that Cooja can emulate [default: `z1`]
>  `duration` | positive integer, duration in seconds [default: 600]
>  `debug` | boolean, for printing debug messages of the RPL library (not available with `sky` because of its limited ROM) [default: `true`]
>  `repeat` | not implemented yet
>  `root` | name of the root mote type, that is, of a C file without its `root-` prefix [default: `dummy`]
>  `sensor` | name of the sensor mote type, that is, of a C file without its `sensor-` prefix [default: `dummy`]
>  `minimum-distance-from-root` | positive number, minimum distance of the other motes from the root [default: 20]
>  `transmission-range` | number greater than `minimum-distance-from-root` [default: 50]
>  `interference-range` | positive number [default: twice the `transmission-range`]
>  `area-square-side` | number greater than or equal to `sqrt(2) * minimum-distance-from-root` [default: 200]
>  `wsn-generation-algorithm` | `quadrants` (random positions in rings around the root) or `grid` [default: `quadrants`]

> There is no **malicious** section in this block ; it would be ignored.


**[experiment]**: one block per experiment, with its name
 
> **simulation**
>
>> Here, the same parameters as for **simulation** in **BASE** can be entered. They override those of the **BASE** block, but the positions of the root and the sensors remain the same.

> **malicious**
> 
>  **Field** | **Value**
>  --- | ---
>  `target` | `z1` or `sky` ; this can be different from the platform of the other motes [default: same as these]
>  `type` | name of the malicious mote type, that is, of a C file without its `malicious-` prefix [default: `sensor`]
>  `building-blocks` | list of [building blocks](building-blocks.md), from `[FRAMEWORK_FOLDER]/templates/building-blocks.json` [default: none]
>  `external-library` | path to a [modified copy](building-blocks.md#using-another-rpl-library) of the RPL library [default: none]
>  `number-malicious-motes` | positive integer, not greater than `number-motes` [default: 1]
>
>> With several malicious motes, all of them have the same type, platform and building blocks. The sensors are divided in as many groups according to their direction from the root, and each malicious mote is placed in the middle of its group. Use the `cooja` command for moving them. In a campaign with a **BASE** block, experiments with a different number of malicious motes still share the positions of the root and the sensors, so that their results can be compared.


**With a specific topology for each simulation**
 
Leave the **BASE** block out. Each experiment then has its own **simulation** section, with the same fields, and its own random network.

**3. Make and run the campaign**

```shell-session
user@host:rpl-attacks>> make_all test-campaign
user@host:rpl-attacks>> wait
user@host:rpl-attacks>> run_all test-campaign
```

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

**Same network for all the simulations**, with and without an attack from several motes:

```json
{
  "BASE": {
    "simulation": {
      "number-motes": 10,
      "duration": 300,
      "root": "echo",
      "sensor": "echo"
    }
  },
  "version": {
    "simulation": {
      "title": "Version number attack",
      "goal": "Show the cost of the global repairs"
    },
    "malicious": {
      "building-blocks": ["increased-version"]
    }
  },
  "flood": {
    "simulation": {
      "title": "Flooding attack with three malicious motes",
      "goal": "Show the impact on the delivery of the messages"
    },
    "malicious": {
      "number-malicious-motes": 3,
      "building-blocks": ["hello-flood"]
    }
  }
}
```

**Another network for each simulation**, with different sizes and platforms:

```json
{
  "small": {
    "simulation": {
      "title": "Small network",
      "number-motes": 5,
      "target": "z1",
      "duration": 120
    },
    "malicious": {
      "building-blocks": ["hello-flood"]
    }
  },
  "large": {
    "simulation": {
      "title": "Larger network",
      "number-motes": 20,
      "target": "sky",
      "duration": 300
    },
    "malicious": {
      "building-blocks": ["hello-flood"]
    }
  }
}
```

The `examples` folder of the framework contains other campaigns.
