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
`results/application.png`, `application.csv` | delivery ratio and latency of the [application messages](campaigns.md#custom-motes), and delivery ratio of the replies from the root, if the motes log these
`results/energest.png`, `energest.csv` | [CPU and low-power time](#cpu-time) of the motes, with the `energest` option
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

## CPU Time

The radio is not the only resource that an attack can exhaust: the motes also process more messages. The `energest` option measures the time that the CPU of each mote is active and in low-power mode, thanks to [Energest](https://docs.contiki-ng.org/en/develop/doc/programming/Energest.html):

```shell-session
user@host:rpl-attacks>> make my-simulation blocks=hello-flood energest=true debug=false
```

In a campaign, set `"energest": true` in the **simulation** section.

!!! warning "Disable the debug messages"

    Printing the debug messages of RPL takes a lot of CPU time. Set `debug` to `false`, otherwise the results mostly show how much is printed. For instance, the CPU of a root under a flooding attack was active 8.6% of the time with these messages, and 2.6% without.

The report then shows the share of time per mote. The values are in `results/energest.csv`, with one row per mote every 10 seconds. The times are cumulative, in seconds:

**Column** | **Content**
--- | ---
`time` | time of the measure in the simulation
`cpu_time` | CPU active
`lpm_time`, `deep_lpm_time` | CPU in low-power and deep low-power mode (the latter is not used by `z1` and `sky`)
`tx_time`, `rx_time` | radio transmitting and listening ; as the radio is always on, prefer `powertracker.csv`

Energest gives times, not energy: this depends on the current consumption of the platform.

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

If the motes exchange application messages, like the `echo` ones, the report also shows the **delivery ratio** and the **latency** of these messages, as well as the delivery ratio of the **replies** from the root. The values are in `results/application.csv`, in the folder of each simulation (`with-malicious` and `without-malicious`). See [*Custom motes*](campaigns.md#custom-motes) for having these with your own motes.

The root only replies to the messages that it receives. Hence, the ratio of the replies tells how the **downward** routes work, separately from the messages lost on their way to the root.

!!! warning "Compare with the simulation without the malicious mote"

    A mote can only have routes through a limited number of direct children, so replies can be lost without any attack in dense networks. See [*Replies are lost without any attack*](troubleshooting.md#replies-are-lost-without-any-attack).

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

