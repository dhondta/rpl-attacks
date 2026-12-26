This section explains how to generate a simulation report and how to fine-tune it.


## Process

**1. Run the experiment/campaign**

With the interactive console:
 
```shell-session
user@host:rpl-attacks>> run_all sample-attacks
```

Or from the command line:

```shell-session
rpl-attacks$ python3 main.py run_all test-campaign
```

When the processing will be done, a first PDF report will be generated and available in each related experiment folder.

If the motes exchange application messages, like the `echo` ones, the report also shows the **delivery ratio** and the **latency** of these messages. The values are in `results/application.csv`, in the folder of each simulation (`with-malicious` and `without-malicious`). See [*Custom motes*](campaigns.md#custom-motes) for having these with your own motes.

**2. Fine-tune the report(s)**

In each experiment folder, edit `report.md`. Especially,

- Insert your comments for each result in the text areas provided for this purpose
- Mix Markdown and HTML to improve the layout as desired

When done, re-generate the report in the interactive console:

```shell-session
user@host:rpl-attacks>> report my-experiment
```

Or from the command line:

```shell-session
rpl-attacks$ python3 main.py report my-experiment
```

