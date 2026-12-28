# -*- coding: utf8 -*-
import matplotlib
matplotlib.use('Agg')  # figures are only saved to files
import networkx
import numpy
from csv import DictReader, DictWriter
from matplotlib import pyplot
from PIL import Image
from io import BytesIO
from ipaddress import ip_address
from os.path import basename, isdir, join, normpath, pardir
from re import escape, finditer, match, MULTILINE
from subprocess import Popen, PIPE

from core.conf.constants import *
from core.utils.helpers import read_config
from core.utils.rpla import get_available_platforms, get_motes_from_simulation


__all__ = [
    'get_application_messages',
    'get_application_replies',
    'get_energest_measures',
    'parsing_chain',
]


# *************************************** MAIN PARSING FUNCTION ****************************************
def parsing_chain(path, logger=None):
    """
    This function chains the conversion and drawings for exploiting the data collected while running a Cooja
     simulation into relevant results.

    :param path: path to the experiment (including [with-|without-malicious])
    :param logger: logging.Logger instance
    """
    assert isdir(path)
    __convert_pcap_to_csv(path, logger)
    __convert_powertracker_log_to_csv(path, logger)
    __draw_dodag(path, logger)
    __draw_network_evolution(path, logger)
    __draw_power_barchart(path, logger)
    if read_config(join(path, pardir)).get('app_messages'):
        messages = get_application_messages(path)
        replies = get_application_replies(path) if read_config(join(path, pardir)).get('app_replies') else None
        __convert_application_messages_to_csv(path, messages, replies, logger)
        __draw_application_barcharts(path, messages, replies, logger)
    if read_config(join(path, pardir)).get('energest'):
        measures = get_energest_measures(path)
        __convert_energest_measures_to_csv(path, measures, logger)
        __draw_energest_barcharts(path, measures, logger)


# *********************************** SIMULATION PARSING FUNCTIONS *************************************
def __convert_pcap_to_csv(path, logger=None):
    """
    This function creates a CSV file (to ./results) from a PCAP file (from ./data).
    This is inspired from https://github.com/sieben/makesense/blob/master/makesense/parser.py.

    :param path: path to the experiment (including [with-|without-malicious])
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Converting PCAP to CSV...")
    data, results = join(path, 'data'), join(path, 'results')
    try:
        p = Popen(['tshark',
                   '-T', 'fields',
                   '-E', 'header=y',
                   '-E', 'separator=,',
                   '-E', 'quote=d',
                   '-e', 'frame.time',
                   '-e', 'frame.len',
                   '-e', 'wpan.src64',
                   '-e', 'wpan.dst64',
                   '-e', 'icmpv6.type',
                   '-e', 'ipv6.src',
                   '-e', 'ipv6.dst',
                   '-e', 'icmpv6.code',
                   '-e', 'data.data',
                   '-r', join(data, 'output.pcap')], stdout=PIPE)
        out, _ = p.communicate()
    except OSError:
        out = b"Tshark is not installed !"
        if logger:
            logger.warning(out)
    with open(join(results, 'pcap.csv'), 'wb') as f:
        f.write(out)


PT_ITEMS = ['monitored', 'on', 'tx', 'rx', 'int']
PT_REGEX = r'^({})_(?P<mote_id>\d+) {} (?P<{}>\d+)'


def __convert_powertracker_log_to_csv(path, logger=None):
    """
    This function creates a CSV file (to ./results) from a PowerTracker log file (from ./data).
    This is inspired from https://github.com/sieben/makesense/blob/master/makesense/parser.py.

    :param path: path to the experiment (including [with-|without-malicious])
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Converting power tracking log to CSV...")
    platforms = [p.capitalize() for p in get_available_platforms()]
    data, results = join(path, 'data'), join(path, 'results')
    with open(join(data, 'powertracker.log')) as f:
        log = f.read()
    iterables, fields = [], ['mote_id']
    for it in PT_ITEMS:
        time_field = '{}_time'.format(it)
        iterables.append(finditer(PT_REGEX.format('|'.join(platforms), it.upper(), time_field), log, MULTILINE))
        fields.append(time_field)
    with open(join(results, 'powertracker.csv'), 'w') as f:
        writer = DictWriter(f, delimiter=',', fieldnames=fields)
        writer.writeheader()
        for matches in zip(*iterables):
            row = {}
            for m in matches:
                row.update((k, int(v)) for k, v in m.groupdict().items())
            for it in PT_ITEMS:
                time_field = '{}_time'.format(it)
                row[time_field] = float(row[time_field] / 10 ** 6)
            writer.writerow(row)


RELATIONSHIP_REGEX = r'^(?P<time>\d+)\s+ID\:(?P<mote_id>\d+)\s+#L\s+(?P<parent_id>\d+)\s+(?P<flag>\d+)$'


def __get_network(path):
    """
    This function collects the motes (from ./simulation.csc) and their changes of parent (from
     ./data/relationships.log).

    :param path: path to the experiment (including [with-|without-malicious])
    :return: positions of the motes, colors of the motes, list of (time, mote, parent, flag)
    """
    simulation = sorted(get_motes_from_simulation(join(path, 'simulation.csc'), as_dictionary=False),
                        key=lambda m: int(m['id']))
    # the Y axis of Cooja points downwards
    motes = {int(m['id']): (float(m['x']), -float(m['y'])) for m in simulation}
    colors = [{'root': 'green', 'malicious': 'red'}.get(m['motetype_identifier'], 'yellow') for m in simulation]
    changes = []
    with open(join(path, 'data', 'relationships.log')) as f:
        for line in f:
            m = match(RELATIONSHIP_REGEX, line.strip())
            if m is not None:
                changes.append(tuple(int(m.group(g)) for g in ('time', 'mote_id', 'parent_id', 'flag')))
    return motes, colors, changes


def __apply_change(parents, change):
    """
    This function updates the parents of the motes with a change ; "#L [parent] 0" means that the parent was removed.
    """
    _, mote, parent, flag = change
    if flag == 1:
        parents[mote] = parent
    elif parents.get(mote) == parent:
        del parents[mote]


def __draw_network(motes, colors, parents, title=None, **kwargs):
    """
    This function draws the network as a PNG.

    :param kwargs: keyword-arguments for pyplot.savefig
    """
    pyplot.clf()
    network = networkx.DiGraph()
    network.add_nodes_from(motes)
    network.add_edges_from((m, p) for m, p in parents.items() if m in motes and p in motes)
    networkx.draw(network, motes, node_color=colors, edgecolors='black', with_labels=True)
    if title is not None:
        pyplot.title(title)
    pyplot.savefig(format='png', **kwargs)


def __draw_dodag(path, logger=None):
    """
    This function draws the final DODAG (to ./results).

    :param path: path to the experiment (including [with-|without-malicious])
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Drawing DODAG to PNG...")
    motes, colors, changes = __get_network(path)
    # first, check if the mote relationships were recorded
    if len(changes) == 0:
        if logger:
            logger.warning("Relationships log file is empty !")
        return
    parents = {}
    for change in changes:
        __apply_change(parents, change)
    __draw_network(motes, colors, parents, fname=join(path, 'results', 'dodag.png'))


def __draw_network_evolution(path, logger=None):
    """
    This function draws the evolution of the network (to ./results) as an animated GIF and as PNG's for its start and
     its end. The duration of the simulation is divided in 100 steps ; only those with a change get a frame.

    :param path: path to the experiment (including [with-|without-malicious])
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Drawing the evolution of the network...")
    motes, colors, changes = __get_network(path)
    name = join(path, 'results', 'wsn-{}'.format(basename(normpath(path))))
    step = read_config(join(path, pardir)).get('duration', DEFAULTS['duration']) * 10 ** 6 // 100
    parents, frames, i = {}, [], 0

    def draw(time):
        buffer = BytesIO()
        __draw_network(motes, colors, parents, "{:.0f} s".format(time / 10 ** 6), fname=buffer, dpi=60)
        frames.append(buffer)

    draw(0)
    while i < len(changes):
        end = (changes[i][0] // step + 1) * step
        while i < len(changes) and changes[i][0] < end:
            __apply_change(parents, changes[i])
            i += 1
        draw(end)
    for suffix, frame in [('start', frames[0]), ('end', frames[-1])]:
        with open('{}_{}.png'.format(name, suffix), 'wb') as f:
            f.write(frame.getvalue())
    images = [Image.open(frame).convert('RGB') for frame in frames]
    images[0].save('{}.gif'.format(name), save_all=True, append_images=images[1:], duration=500, loop=0)


def __draw_power_barchart(path, logger=None):
    """
    This function plots the average power tracking data from the CSV at:
     [EXPERIMENT]/[with-|without-malicious]/results/powertracker.csv

    :param path: path to the experiment (including [with-|without-malicious])
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Drawing power bar chart to PNG...")
    pyplot.clf()
    # the radio is always on as Contiki-NG's CSMA has no duty cycling ; hence, ON time (still in powertracker.csv) would
    #  only hide the other measures
    items = ['tx', 'rx', 'int']
    # statistics are cumulative, hence only keep the last measure of each mote
    data = {}
    with open(join(path, 'results', 'powertracker.csv')) as f:
        for row in DictReader(f):
            monitored = float(row['monitored_time'])
            if monitored > 0:
                data[int(row['mote_id'])] = {i: 100 * float(row[i + '_time']) / monitored for i in items}
    n = len(data)
    # prepare series' data for the chart
    ind = numpy.arange(n)
    series = {i: [] for i in items}
    for mid, avg in sorted(data.items(), key=lambda x: x[0]):
        for k, v in series.items():
            v.append(avg[k])
    width = 0.25
    plots = []
    for i, (s, color) in enumerate(zip(items, ['b', 'g', 'y'])):
        plots.append(pyplot.bar(ind + (i - 1) * width, series[s], width, color=color))
    pyplot.title("Power tracking per mote")
    pyplot.xticks(ind, tuple(sorted(data.keys())))
    pyplot.ylabel("Radio time (%)")
    pyplot.legend(tuple(p[0] for p in plots), tuple(i.upper() for i in items))
    pyplot.savefig(join(path, 'results', 'powertracking.png'))


SERIAL_REGEX = r'^(?P<time>\d+)\s+ID\:(?P<mote_id>\d+)\s+.*?'
ADDRESS_REGEX = SERIAL_REGEX + r'Tentative link-local IPv6 address: (?P<address>\S+)$'
SENT_REGEX = SERIAL_REGEX + escape(APP_SENT) + r'\S+ \(msg: (?P<message>.*)\)$'
RECEIVED_REGEX = SERIAL_REGEX + escape(APP_RECEIVED) + r"'(?P<message>.*)' from (?P<address>\S+)$"
REPLY_SENT_REGEX = SERIAL_REGEX + escape(APP_REPLY_SENT) + r'(?P<message>.*)$'
REPLY_RECEIVED_REGEX = SERIAL_REGEX + escape(APP_REPLY_RECEIVED) + r"'(?P<message>.*)'$"


def get_application_messages(path):
    """
    This function matches the messages sent by the sensors with those received by the root (from ./data/serial.log).
     Each message of a given sensor must be unique, e.g. thanks to a sequence number.

    :param path: path to the experiment (including [with-|without-malicious])
    :return: dictionary with, for each sensor, the list of its messages as [time sent, time received or None] (in us)
    """
    return __match_application_messages(path)[0]


def get_application_replies(path):
    """
    This function matches the replies sent by the root with those received by the sensors (from ./data/serial.log). A
     reply is for the sensor whose message was logged just before by the root. Each reply to a given sensor must be
     unique, e.g. thanks to a sequence number.

    :param path: path to the experiment (including [with-|without-malicious])
    :return: dictionary with, for each sensor, the list of the replies as [time sent, time received or None] (in us)
    """
    return __match_application_messages(path)[1]


def __match_application_messages(path):
    """
    This function collects the application messages and the replies per sensor (see the two functions above).
    """
    motes = get_motes_from_simulation(join(path, 'simulation.csc'), as_dictionary=False)
    messages = {int(m['id']): {} for m in motes if m['motetype_identifier'] == 'sensor'}
    replies = {mote_id: {} for mote_id in messages}
    ids, last_senders = {}, {}

    def interface_id(address):
        try:
            return int(ip_address(address)) & (2 ** 64 - 1)
        except ValueError:  # e.g. mixed with another output
            return

    with open(join(path, 'data', 'serial.log'), errors='replace') as f:
        for line in f:
            line = line.rstrip('\r\n')
            m = match(ADDRESS_REGEX, line)
            if m is not None:
                ids[interface_id(m.group('address'))] = int(m.group('mote_id'))
                continue
            m = match(SENT_REGEX, line)
            if m is not None:
                if int(m.group('mote_id')) in messages:
                    messages[int(m.group('mote_id'))][m.group('message')] = [int(m.group('time')), None]
                continue
            m = match(RECEIVED_REGEX, line)
            if m is not None:
                sender = last_senders[m.group('mote_id')] = ids.get(interface_id(m.group('address')))
                sent = messages.get(sender, {}).get(m.group('message'))
                if sent is not None and sent[1] is None:  # a message could be received twice
                    sent[1] = int(m.group('time'))
                continue
            m = match(REPLY_SENT_REGEX, line)
            if m is not None:
                # the sender is forgotten, so that a reply is never attributed to the sender of an older message
                sender = last_senders.pop(m.group('mote_id'), None)
                if sender in replies:
                    replies[sender][m.group('message')] = [int(m.group('time')), None]
                continue
            m = match(REPLY_RECEIVED_REGEX, line)
            if m is not None:
                sent = replies.get(int(m.group('mote_id')), {}).get(m.group('message'))
                if sent is not None and sent[1] is None:
                    sent[1] = int(m.group('time'))
    return tuple({mote_id: list(sent.values()) for mote_id, sent in sorted(d.items())} for d in (messages, replies))


def __get_latencies(messages):
    """
    This function gets the latencies, in milliseconds, of the messages that were received.
    """
    return [(received - sent) / 1000 for sent, received in messages if received is not None]


def __convert_application_messages_to_csv(path, messages, replies=None, logger=None):
    """
    This function creates a CSV file (to ./results) with the delivery ratio and the latency for each sensor.

    :param path: path to the experiment (including [with-|without-malicious])
    :param messages: application messages per sensor
    :param replies: replies of the root per sensor, None if the motes do not log these
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Computing delivery ratio and latency...")
    fields = ['mote_id', 'sent', 'received', 'delivery_ratio', 'average_latency_ms', 'maximum_latency_ms']
    if replies is not None:
        fields += ['replies_sent', 'replies_received', 'replies_delivery_ratio']
    with open(join(path, 'results', 'application.csv'), 'w') as f:
        writer = DictWriter(f, delimiter=',', fieldnames=fields)
        writer.writeheader()
        for mote_id, sent in messages.items():
            latencies = __get_latencies(sent)
            row = {'mote_id': mote_id, 'sent': len(sent), 'received': len(latencies)}
            if len(sent) > 0:
                row['delivery_ratio'] = round(len(latencies) / len(sent), 4)
            if len(latencies) > 0:
                row['average_latency_ms'] = round(sum(latencies) / len(latencies), 1)
                row['maximum_latency_ms'] = round(max(latencies), 1)
            if replies is not None:
                row['replies_sent'] = len(replies[mote_id])
                row['replies_received'] = len(__get_latencies(replies[mote_id]))
                if len(replies[mote_id]) > 0:
                    row['replies_delivery_ratio'] = round(row['replies_received'] / row['replies_sent'], 4)
            writer.writerow(row)


def __draw_application_barcharts(path, messages, replies=None, logger=None):
    """
    This function plots the delivery ratio and the average latency for each sensor (to ./results).

    :param path: path to the experiment (including [with-|without-malicious])
    :param messages: application messages per sensor
    :param replies: replies of the root per sensor, None if the motes do not log these
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Drawing delivery ratio and latency bar charts to PNG...")
    latencies = {mote_id: __get_latencies(sent) for mote_id, sent in messages.items()}
    charts = [("Messages received by the root", messages, 'b')]
    if replies is not None:
        charts.append(("Replies received by the sensors", replies, 'c'))
    ind, labels, rows = numpy.arange(len(messages)), tuple(messages), len(charts) + 1
    figure = pyplot.figure(figsize=(6.4, 2.4 * rows))
    for row, (title, sent, color) in enumerate(charts, 1):
        received = {mote_id: len(__get_latencies(sent[mote_id])) for mote_id in messages}
        axes = figure.add_subplot(rows, 1, row)
        bars = axes.bar(ind, [100 * received[i] / max(len(sent[i]), 1) for i in messages], color=color)
        # a mote that did not join the DODAG does not send anything, hence the ratio is not enough
        axes.bar_label(bars, ['{}/{}'.format(received[i], len(sent[i])) for i in messages], fontsize=7)
        axes.set_title("{} ({} of {})".format(title, sum(received.values()), sum(map(len, sent.values()))))
        axes.set_ylabel("Delivery ratio (%)")
        axes.set_ylim(0, 110)
        axes.set_xticks(ind, labels)
    axes = figure.add_subplot(rows, 1, rows)
    axes.bar(ind, [sum(latencies[i]) / max(len(latencies[i]), 1) for i in messages], color='g')
    axes.set_ylabel("Average latency (ms)")
    axes.set_xlabel("Mote")
    axes.set_xticks(ind, labels)
    figure.tight_layout()
    figure.savefig(join(path, 'results', 'application.png'))
    pyplot.close(figure)


ENERGEST_REGEX = r'^(?P<time>\d+)\s+ID\:(?P<mote_id>\d+)\s+#E (?P<ticks>\d+ \d+ \d+ \d+ \d+)/(?P<second>\d+)$'
ENERGEST_ITEMS = ['cpu', 'lpm', 'deep_lpm', 'tx', 'rx']


def get_energest_measures(path):
    """
    This function collects the time spent by the motes in each state (from ./data/serial.log), as periodically printed
     by energest-log.c.

    :param path: path to the experiment (including [with-|without-malicious])
    :return: list of dictionaries with the mote, the time of the measure and the cumulative time per state (in seconds)
    """
    measures = []
    with open(join(path, 'data', 'serial.log'), errors='replace') as f:
        for line in f:
            m = match(ENERGEST_REGEX, line.rstrip('\r\n'))
            if m is not None:
                measure = {'mote_id': int(m.group('mote_id')), 'time': int(m.group('time')) / 10 ** 6}
                for item, ticks in zip(ENERGEST_ITEMS, m.group('ticks').split()):
                    measure[item + '_time'] = round(int(ticks) / int(m.group('second')), 6)
                measures.append(measure)
    return measures


def __convert_energest_measures_to_csv(path, measures, logger=None):
    """
    This function creates a CSV file (to ./results) with the measures of Energest.

    :param path: path to the experiment (including [with-|without-malicious])
    :param measures: measures of Energest
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Converting the measures of Energest to CSV...")
    with open(join(path, 'results', 'energest.csv'), 'w') as f:
        writer = DictWriter(f, delimiter=',', fieldnames=['mote_id', 'time'] + [i + '_time' for i in ENERGEST_ITEMS])
        writer.writeheader()
        writer.writerows(measures)


def __draw_energest_barcharts(path, measures, logger=None):
    """
    This function plots the share of time that the CPU of each mote was active and in low-power mode (to ./results).

    :param path: path to the experiment (including [with-|without-malicious])
    :param measures: measures of Energest
    :param logger: logging.Logger instance
    """
    if logger:
        logger.debug(" > Drawing CPU and low-power time bar charts to PNG...")
    if len(measures) == 0 and logger:
        logger.warning("No measure of Energest ; the simulation should last more than 10 seconds")
    pyplot.clf()
    # measures are cumulative, hence only keep the last one of each mote
    last = {m['mote_id']: m for m in measures}
    motes = sorted(last)
    active = [last[i]['cpu_time'] for i in motes]
    low_power = [last[i]['lpm_time'] + last[i]['deep_lpm_time'] for i in motes]
    ind = numpy.arange(len(motes))
    # the CPU is mostly in low-power mode, hence both would not be readable with the same scale
    for i, (label, times, color) in enumerate([("CPU time (%)", active, 'b'), ("Low-power time (%)", low_power, 'g')]):
        axes = pyplot.subplot(2, 1, i + 1)
        axes.bar(ind, [100 * t / (a + l) for t, a, l in zip(times, active, low_power)], color=color)
        axes.set_ylabel(label)
        axes.set_xticks(ind, motes)
        if i == 0:
            axes.set_title("CPU activity per mote")
    axes.set_xlabel("Mote")
    pyplot.tight_layout()
    pyplot.savefig(join(path, 'results', 'energest.png'))
