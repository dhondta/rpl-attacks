#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest
from itertools import combinations
from jinja2 import Environment, FileSystemLoader
from math import hypot
from os import makedirs
from os.path import join
from tempfile import TemporaryDirectory

from core.common.wsngenerator import grid, place_malicious, quadrants
from core.conf.constants import DEFAULTS, TEMPLATES_FOLDER
from core.utils.parser import get_application_messages, get_application_replies
from core.utils.rpla import logs_application_messages, logs_application_replies, write_template


MOTE = """
    <mote>
        <x>0</x>
        <y>0</y>
        <id>{}</id>
      <motetype_identifier>{}</motetype_identifier>
    </mote>
"""
SERIAL = """\
100\tID:1\t[INFO: Main      ] Tentative link-local IPv6 address: fe80::c30c:0:0:1
100\tID:2\t[INFO: Main      ] Tentative link-local IPv6 address: fe80::c30c:0:0:2
1000\tID:1\t[INFO: App       ] Client sending to fd00::c30c:0:0:0 (msg: Hello 1 from the client)
2000\tID:2\t[INFO: App       ] Client sending to fd00::c30c:0:0:0 (msg: Hello 1 from the client)
5000\tID:0\t[INFO: App       ] Server received: 'Hello 1 from the client' from fd00::c30c:0:0:2
6000\tID:0\t[INFO: App       ] Server received: 'Hello 1 from the client' from fd00::c30c:0:0:2
7000\tID:0\t[INFO: App       ] Server received: 'Hello 9 from the client' from fd00::c30c:0:0:1
8000\tID:1\t[INFO: App       ] Client sending to fd00::c30c:0:0:0 (msg: Hello 2 from the client)
9000\tID:0\t[INFO: App       ] Server received: 'Hello 2 from the client' from fd00::c30c:0:0:1
9500\tID:0\t[INFO: App       ] Server received: 'Hello 2 from the client' from not-an-address
"""
REPLIES = """\
9600\tID:0\t[INFO: App       ] Responding with message: Reply - (1)
10000\tID:0\t[INFO: App       ] Server received: 'Hello 3 from the client' from fd00::c30c:0:0:1
10100\tID:0\t[INFO: App       ] Responding with message: Reply - (2)
10200\tID:0\t[INFO: App       ] Server received: 'Hello 3 from the client' from fd00::c30c:0:0:2
10300\tID:0\t[INFO: App       ] Responding with message: Reply - (3)
10400\tID:0\t[INFO: App       ] Responding with message: Reply - (4)
11000\tID:2\t[INFO: App       ] Response from the server: 'Reply - (3)'
12000\tID:2\t[INFO: App       ] Response from the server: 'Reply - (3)'
13000\tID:2\t[INFO: App       ] Response from the server: 'Reply - (2)'
"""


class TestACustomMotes(unittest.TestCase):
    """ 10. Custom motes and their application messages """

    def write_simulation(self, path, serial):
        makedirs(join(path, 'data'))
        with open(join(path, 'simulation.csc'), 'w') as f:
            f.write(''.join(MOTE.format(i, t) for i, t in enumerate(['root', 'sensor', 'sensor', 'sensor'])))
        with open(join(path, 'data', 'serial.log'), 'w') as f:
            f.write(serial)

    def test1_c_files_are_not_rendered(self):
        """ > Are the C files copied as is ? """
        source = "static int a[1][1] = {{0}}; /* {% raw %} {# #} */\n"
        with TemporaryDirectory() as src, TemporaryDirectory() as dst:
            for path in (src, dst):
                makedirs(join(path, 'motes'))
            with open(join(src, 'motes', 'sensor.c'), 'w') as f:
                f.write(source)
            write_template(dst, Environment(loader=FileSystemLoader(src)), 'motes/sensor.c')
            with open(join(dst, 'motes', 'sensor.c')) as f:
                self.assertEqual(f.read(), source)

    def test2_application_messages_are_matched(self):
        """ > Are lost, repeated and unknown messages correctly handled ? """
        with TemporaryDirectory() as path:
            self.write_simulation(path, SERIAL)
            self.assertEqual(get_application_messages(path), {1: [[1000, None], [8000, 9000]], 2: [[2000, 5000]], 3: []})
            self.assertEqual(get_application_replies(path), {1: [], 2: [], 3: []})

    def test3_echo_motes_log_their_messages(self):
        """ > Are the motes that log application messages recognized ? """
        for mote_type, expected in [('echo', True), ('dummy', False)]:
            with TemporaryDirectory() as path:
                for name in ('root', 'sensor'):
                    with open(join(TEMPLATES_FOLDER, 'experiment', 'motes', '{}-{}.c'.format(name, mote_type))) as src:
                        with open(join(path, name + '.c'), 'w') as dst:
                            dst.write(src.read())
                self.assertIs(logs_application_messages(path), expected)
                self.assertIs(logs_application_replies(path), expected)
                # motes that log their messages but not the replies
                with open(join(path, 'root.c')) as f:
                    source = f.read()
                with open(join(path, 'root.c'), 'w') as f:
                    f.write(source.replace("Responding with", "Sending"))
                self.assertIs(logs_application_messages(path), expected)
                self.assertFalse(logs_application_replies(path))

    def test4_replies_are_matched(self):
        """ > Are the replies attributed to the right sensor, including lost, repeated and unexpected ones ? """
        with TemporaryDirectory() as path:
            self.write_simulation(path, SERIAL + REPLIES)
            # replies 1 and 4 do not follow a message from a known sensor ; reply 2 was not for mote 2
            self.assertEqual(get_application_replies(path), {1: [[10100, None]], 2: [[10300, 11000]], 3: []})


class TestBMaliciousMotes(unittest.TestCase):
    """ 11. Placement of the malicious motes """

    def test1_number_and_identifiers(self):
        """ > Are the malicious motes added after the sensors, away from the root and from each other ? """
        for algorithm in (quadrants, grid):
            for count in (1, 2, 3, 10):
                motes = algorithm(defaults=DEFAULTS, n=10, n_malicious=count)
                malicious = [m for m in motes if m['type'] == 'malicious']
                self.assertEqual([m['id'] for m in motes], [*range(11 + count)])
                self.assertEqual([m['id'] for m in malicious], [*range(11, 11 + count)])
                for m in malicious:
                    self.assertGreaterEqual(hypot(m['x'], m['y']), DEFAULTS["minimum-distance-from-root"] - 1e-6)
                for m1, m2 in combinations(malicious, 2):
                    self.assertGreater(hypot(m1['x'] - m2['x'], m1['y'] - m2['y']), 0)

    def test2_replacement(self):
        """ > Does changing the number of malicious motes keep the other motes ? """
        motes = quadrants(defaults=DEFAULTS, n=10)
        self.assertEqual(place_malicious(place_malicious(motes, 3, 20), 1, 20), motes)

    def test3_direction(self):
        """ > Is a malicious mote pushed away from the root in the direction of its sensors ? """
        motes = [{'id': 0, 'type': 'root', 'x': 0, 'y': 0}, {'id': 1, 'type': 'sensor', 'x': 0, 'y': -10}]
        malicious = place_malicious(motes, 1, 20)[-1]
        self.assertAlmostEqual(malicious['x'], 0)
        self.assertAlmostEqual(malicious['y'], -20)
