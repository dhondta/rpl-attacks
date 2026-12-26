This section explains the results of an experiment, how to generate its report and how to fine-tune it.

-----

## Results

The folder of an experiment contains:

- `report.pdf` and its source, `report.md`
- `simulation.conf`: the parameters of the experiment
- `without-malicious` and `with-malicious`: the two simulations, with the following files

**File** | **Content**
--- | ---
`results/dodag.png` | final DODAG, that is, the parent of each mote (root in green, malicious motes in red)
`results/wsn-*.gif` | evolution of the DODAG during the simulation ; the `_start` and `_end` pictures are the first and last ones
`results/powertracking.png`, `powertracker.csv` | percentage of time (PNG) and seconds (CSV) that the radio of each mote spent transmitting (`TX`), receiving (`RX`) and disturbed by interferences (`INT`)
`results/application.png`, `application.csv` | delivery ratio and latency of the [application messages](campaigns.md#custom-motes), if the motes log these
`results/pcap.csv` | main fields of the packets (requires TShark)
`data/output.pcap` | packet capture, for Wireshark
`data/serial.log` | output of the motes, with the time in microseconds
`data/rpl.log` | messages logged by RPL, unless `debug` is disabled or the target is `sky`
`data/relationships.log` | changes of parent

!!! info "Radio always on"

    Contiki-NG does not turn the radio off between the transmissions with the CSMA layer that the framework uses. Hence, the `ON` time of `powertracker.csv` is not an indicator of the energy consumption.

For instance, this lists the ranks that each mote advertised, which reveals a decreased rank attack:

```shell-session
$ tshark -r with-malicious/data/output.pcap -Y "icmpv6.type == 155 && icmpv6.code == 1" \
    -T fields -e wpan.src64 -e icmpv6.rpl.dio.rank | sort | uniq -c
```

-----

## Process

**1. Run the experiment/campaign**

With the interactive console:
 
```shell-session
user@host:rpl-attacks>> run_all test-campaign
```

Or from the command line:

```shell-session
rpl-attacks$ python3 main.py run_all test-campaign
```

Once done, a first PDF report is available in the folder of each experiment.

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

