#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest
from os.path import exists, expanduser, join

from core.commands import clean, make, run
from core.conf.constants import EXPERIMENT_FOLDER
from core.utils.parser import get_application_messages
from core.utils.rpla import set_motes_to_simulation


SIM = 'test-blackhole'
RELAY, VICTIM = 1, 2
# the victim is out of the range of the root (50m) ; it needs either the relay or the malicious mote
MOTES = [
    {'id': 0, 'type': 'root', 'x': 0, 'y': 0, 'z': 0},
    {'id': RELAY, 'type': 'sensor', 'x': 40, 'y': 20, 'z': 0},
    {'id': VICTIM, 'type': 'sensor', 'x': 80, 'y': 0, 'z': 0},
    {'id': 3, 'type': 'malicious', 'x': 40, 'y': 0, 'z': 0},
]


class TestCBlackhole(unittest.TestCase):
    """ 12. Blackhole attack, simulated on a fixed network """

    path = expanduser(join(EXPERIMENT_FOLDER, SIM))

    @classmethod
    def setUpClass(cls):
        if exists(cls.path):
            raise unittest.SkipTest("experiment '{}' already exists".format(SIM))
        cls.addClassCleanup(clean, SIM, ask=False, silent=True)
        make(SIM, ask=False, silent=True, n=2, duration=120, mtype_root='echo', mtype_sensor='echo',
             blocks=['decreased-rank', 'drop-messages'])
        for sim, motes in [('without', MOTES[:-1]), ('with', MOTES)]:
            set_motes_to_simulation(join(cls.path, sim + '-malicious', 'simulation.csc'), motes)
        run(SIM, silent=True)

    def delivery_ratio(self, sim, mote_id):
        messages = get_application_messages(join(self.path, sim + '-malicious'))[mote_id]
        self.assertGreater(len(messages), 0)
        return sum(received is not None for _, received in messages) / len(messages)

    def test1_messages_arrive_without_the_attack(self):
        """ > Does the root receive the messages without the attack ? """
        for mote_id in (RELAY, VICTIM):
            self.assertGreater(self.delivery_ratio('without', mote_id), .5)

    def test2_messages_are_dropped(self):
        """ > Are the messages dropped if they go through the malicious mote, and only these ? """
        self.assertGreater(self.delivery_ratio('with', RELAY), .5)
        self.assertLess(self.delivery_ratio('with', VICTIM), .5)
