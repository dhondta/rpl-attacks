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

- **BASE** holds the network and the parameters shared by all the experiments. It has no **malicious** section ; it would be ignored.
- Each other block is an **experiment**, with its name. Its **simulation** section overrides the parameters of **BASE**, but the positions of the root and the sensors remain the same.

**With a specific topology for each simulation**

Leave the **BASE** block out. Each experiment then has its own **simulation** section, with the same fields, and its own random network.

**3. Make and run the campaign**

```shell-session
user@host:rpl-attacks>> make_all test-campaign
user@host:rpl-attacks>> wait
user@host:rpl-attacks>> run_all test-campaign
```

-----

## Fields

### Simulation

**Field** | **Value** | **Default**
--- | --- | ---
`title` | title of the simulation | `Default title`
`goal` | goal, displayed in the *Notes* window of Cooja | empty
`notes` | notes, displayed after the goal | empty
`number-motes` | number of sensors, without the root and the malicious motes | `10`
`target` | platform of the motes: `z1` or `sky` | `z1`
`duration` | duration in seconds | `600`
`debug` | log the debug messages of RPL (not available with `sky` because of its limited ROM) | `true`
`energest` | measure the [CPU and low-power time](report.md#cpu-time) of the motes | `false`
`root` | type of the root, that is, the name of a C file without its `root-` prefix | `dummy`
`sensor` | type of the sensors, that is, the name of a C file without its `sensor-` prefix | `dummy`
`minimum-distance-from-root` | minimum distance of the other motes from the root | `20`
`transmission-range` | number greater than `minimum-distance-from-root` | `50`
`interference-range` | positive number | twice `transmission-range`
`area-square-side` | number not less than `sqrt(2) * minimum-distance-from-root` | `200`
`wsn-generation-algorithm` | `quadrants` (random positions in rings around the root) or `grid` | `quadrants`
`repeat` | not implemented yet | `1`

### Malicious

**Field** | **Value** | **Default**
--- | --- | ---
`building-blocks` | list of [building blocks](building-blocks.md) | none
`number-malicious-motes` | positive integer, not greater than `number-motes` | `1`
`type` | type of the malicious motes, that is, the name of a C file without its `malicious-` prefix | `sensor`
`target` | `z1` or `sky` ; it can differ from the platform of the other motes | same as the others
`external-library` | path to a [modified copy](building-blocks.md#using-another-rpl-library) of the RPL library | none

The C files are in `[FRAMEWORK_FOLDER]/templates/experiment/motes/`.

!!! info "Several malicious motes"

    All of them have the same type, platform and building blocks. The sensors are divided in as many groups according to their direction from the root, and each malicious mote is placed in the middle of its group. Use the `cooja` command for moving them.

    With a **BASE** block, experiments with a different number of malicious motes still share the positions of the root and the sensors, so that their results can be compared.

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

Each message of a mote must be unique, e.g. with a sequence number. The latency is measured between these two lines, hence it includes a few milliseconds for printing them.

If the root replies, the delivery ratio of the **replies** is also computed when these are logged. This is optional.

```c
/* in the root, after the line above and before replying */
LOG_INFO("Responding with message: %s\n", buf);

/* in the sensor, when receiving the reply */
LOG_INFO("Response from the server: '%.*s'\n", datalen, (const char *)data);
```

A reply is attributed to the sensor whose message was logged just before by the root. Each reply must be unique too.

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
