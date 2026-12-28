#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest
from csv import DictReader
from math import cos, pi, sin
from os.path import exists, expanduser, join

from core.commands import clean, make, run
from core.conf.constants import EXPERIMENT_FOLDER
from core.utils.parser import get_application_messages, get_application_replies, get_energest_measures
from core.utils.rpla import get_max_neighbors, set_motes_to_simulation


RELAY, VICTIM = 1, 2
# the victim is out of the range of the root (50m) ; it needs either the relay or the malicious mote
MOTES = [
    {'id': 0, 'type': 'root', 'x': 0, 'y': 0, 'z': 0},
    {'id': RELAY, 'type': 'sensor', 'x': 40, 'y': 20, 'z': 0},
    {'id': VICTIM, 'type': 'sensor', 'x': 80, 'y': 0, 'z': 0},
    {'id': 3, 'type': 'malicious', 'x': 40, 'y': 0, 'z': 0},
]


class AttackTestCase(unittest.TestCase):
    """ Simulation of an attack on a fixed network """

    @classmethod
    def simulate(cls, name, blocks, duration, motes=MOTES, **kwargs):
        cls.path = expanduser(join(EXPERIMENT_FOLDER, name))
        if exists(cls.path):
            raise unittest.SkipTest("experiment '{}' already exists".format(name))
        cls.addClassCleanup(clean, name, ask=False, silent=True)
        make(name, ask=False, silent=True, n=len(motes) - 2, duration=duration, mtype_root='echo', mtype_sensor='echo',
             blocks=blocks, **kwargs)
        for sim, sim_motes in [('without', motes[:-1]), ('with', motes)]:
            set_motes_to_simulation(join(cls.path, sim + '-malicious', 'simulation.csc'), sim_motes)
        run(name, silent=True)

    def delivery_ratio(self, sim, mote_id):
        messages = get_application_messages(join(self.path, sim + '-malicious'))[mote_id]
        self.assertGreater(len(messages), 0)
        return sum(received is not None for _, received in messages) / len(messages)

    def replies_ratio(self, sim, mote_id):
        replies = get_application_replies(join(self.path, sim + '-malicious'))[mote_id]
        self.assertGreater(len(replies), 0)
        return sum(received is not None for _, received in replies) / len(replies)

    def count_logs(self, sim, mote_id, message):
        """ Count the RPL messages logged by a mote that contain the given text """
        with open(join(self.path, sim + '-malicious', 'data', 'rpl.log'), errors='replace') as f:
            return sum('\tID:{}\t'.format(mote_id) in line and message in line for line in f)


class TestCBlackhole(AttackTestCase):
    """ 12. Blackhole attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-blackhole', ['decreased-rank', 'drop-messages'], 120, energest=True)

    def test1_messages_arrive_without_the_attack(self):
        """ > Does the root receive the messages without the attack ? """
        for mote_id in (RELAY, VICTIM):
            self.assertGreater(self.delivery_ratio('without', mote_id), .5)

    def test2_messages_are_dropped(self):
        """ > Are the messages dropped if they go through the malicious mote, and only these ? """
        self.assertGreater(self.delivery_ratio('with', RELAY), .5)
        self.assertLess(self.delivery_ratio('with', VICTIM), .5)

    def test3_cpu_time_is_measured(self):
        """ > Is the CPU and low-power time of all the motes measured with the 'energest' option ? """
        for sim, motes in [('without', MOTES[:-1]), ('with', MOTES)]:
            path = join(self.path, sim + '-malicious')
            measures = {m['mote_id']: m for m in get_energest_measures(path)}  # keep the last ones
            self.assertEqual(sorted(measures), [m['id'] for m in motes])
            for m in measures.values():
                self.assertGreater(m['cpu_time'], 0)
                self.assertGreater(m['lpm_time'], m['cpu_time'])
                # a mote starts up to 1 second after the beginning of the simulation
                self.assertAlmostEqual(m['cpu_time'] + m['lpm_time'], m['time'], delta=3)
            for filename in ('energest.csv', 'energest.png'):
                self.assertTrue(exists(join(path, 'results', filename)))
        with open(join(self.path, 'report.md')) as f:
            self.assertIn('energest.png', f.read())


    def test4_replies_are_reported(self):
        """ > Is the delivery ratio of the replies from the root in the results ? """
        for sim in ('without', 'with'):
            path = join(self.path, sim + '-malicious')
            replies = get_application_replies(path)
            with open(join(path, 'results', 'application.csv')) as f:
                rows = {int(row['mote_id']): row for row in DictReader(f)}
            self.assertEqual(sorted(rows), [RELAY, VICTIM])
            for mote_id, row in rows.items():
                # the root replies to each message that it receives
                self.assertEqual(int(row['replies_sent']), len(replies[mote_id]))
                self.assertGreaterEqual(int(row['replies_sent']), int(row['received']))
                self.assertEqual(int(row['replies_received']), sum(r is not None for _, r in replies[mote_id]))
            self.assertGreater(float(rows[RELAY]['replies_delivery_ratio']), .5)
        with open(join(self.path, 'report.md')) as f:
            self.assertIn('the replies of the root', f.read())


class TestDSelectiveForwarding(AttackTestCase):
    """ 13. Selective forwarding attack """

    @classmethod
    def setUpClass(cls):
        # messages are dropped at random ; there must be enough of them (about 40 per sensor) for a reliable result
        cls.simulate('test-selective-forwarding', ['decreased-rank', 'selective-forwarding'], 600)

    def test1_messages_arrive_without_the_attack(self):
        """ > Does the root receive the messages without the attack ? """
        for mote_id in (RELAY, VICTIM):
            self.assertGreater(self.delivery_ratio('without', mote_id), .9)

    def test2_some_messages_are_dropped(self):
        """ > Is only a part of the messages that go through the malicious mote dropped ? """
        self.assertGreater(self.delivery_ratio('with', RELAY), .9)
        self.assertGreater(self.delivery_ratio('with', VICTIM), .1)
        self.assertLess(self.delivery_ratio('with', VICTIM), .9)

    def test3_cpu_time_is_not_measured(self):
        """ > Is nothing measured without the 'energest' option ? """
        self.assertEqual(get_energest_measures(join(self.path, 'with-malicious')), [])
        self.assertFalse(exists(join(self.path, 'with-malicious', 'results', 'energest.png')))
        with open(join(self.path, 'report.md')) as f:
            self.assertNotIn('energest.png', f.read())


class TestFDenseNetwork(AttackTestCase):
    """ 15. Network with many motes next to the root """

    # 8 sensors around the root ; by default, the neighbor table of the z1 only allows 5 direct children
    SENSORS = [{'id': i + 1, 'type': 'sensor', 'x': 30 * cos(i * pi / 4), 'y': 30 * sin(i * pi / 4), 'z': 0}
               for i in range(8)]

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-dense-network', ['hello-flood'], 90,
                     motes=MOTES[:1] + cls.SENSORS + [{'id': 9, 'type': 'malicious', 'x': 0, 'y': 45, 'z': 0}])

    def test1_all_sensors_get_replies(self):
        """ > Does the root have a route to each sensor without the attack ? """
        for mote_id, replies in get_application_replies(join(self.path, 'without-malicious')).items():
            self.assertGreater(len(replies), 0)
            self.assertGreater(sum(received is not None for _, received in replies) / len(replies), .5, mote_id)

    def test2_size_of_the_neighbor_table(self):
        """ > Is there room for more neighbors, unless the memory is needed for the routes ? """
        for energest in (False, True):
            sizes = [get_max_neighbors(max_routes, energest) for max_routes in range(3, 60)]
            self.assertEqual(sizes, sorted(sizes, reverse=True))
            self.assertEqual((sizes[0], sizes[-1]), (16, 8))
        self.assertEqual(get_max_neighbors(22), 16)  # 20 sensors and 1 malicious mote


class TestGDioSuppression(AttackTestCase):
    """ 16. DIO suppression attack """

    @classmethod
    def setUpClass(cls):
        # the victim is out of the range of the malicious mote ; it can only join the network through the relay
        cls.simulate('test-dio-suppression', ['dio-suppression'], 60, motes=[
            {'id': 0, 'type': 'root', 'x': 0, 'y': 0, 'z': 0},
            {'id': RELAY, 'type': 'sensor', 'x': 40, 'y': 20, 'z': 0},
            {'id': VICTIM, 'type': 'sensor', 'x': 80, 'y': 30, 'z': 0},
            {'id': 3, 'type': 'malicious', 'x': 20, 'y': -20, 'z': 0},
        ])

    def test1_dios_are_suppressed(self):
        """ > Does the neighbor of the malicious mote stop sending DIOs ? """
        self.assertGreater(self.count_logs('without', RELAY, "Sending a multicast-DIO"), 2)
        self.assertLessEqual(self.count_logs('with', RELAY, "Sending a multicast-DIO"), 2)

    def test2_victim_does_not_join(self):
        """ > Is the mote behind this neighbor kept out of the network ? """
        self.assertGreater(self.delivery_ratio('without', VICTIM), .5)
        self.assertGreater(self.delivery_ratio('with', RELAY), .5)
        self.assertEqual(self.count_logs('with', VICTIM, "Joined DAG"), 0)
        self.assertEqual(get_application_messages(join(self.path, 'with-malicious'))[VICTIM], [])


class TestHFakeRoutes(AttackTestCase):
    """ 17. Routing table overload """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-fake-routes', ['fake-routes'], 90)

    def test1_replies_are_lost(self):
        """ > Are the replies of the root lost, but not the messages that it receives ? """
        self.assertGreater(self.replies_ratio('without', VICTIM), .5)
        self.assertLess(self.replies_ratio('with', VICTIM), .5)
        for mote_id in (RELAY, VICTIM):
            self.assertGreater(self.delivery_ratio('with', mote_id), .5)

    def test2_routing_table_is_full(self):
        """ > Has the root no room for more routes ? """
        self.assertEqual(self.count_logs('without', 0, "No space for more route entries"), 0)
        self.assertGreater(self.count_logs('with', 0, "No space for more route entries"), 0)


class TestIInconsistency(AttackTestCase):
    """ 18. DODAG inconsistency attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-inconsistency', ['decreased-rank', 'inconsistency'], 90)

    def test1_messages_are_lost(self):
        """ > Are the messages lost if they go through the malicious mote, and only these ? """
        self.assertGreater(self.delivery_ratio('without', VICTIM), .5)
        self.assertGreater(self.delivery_ratio('with', RELAY), .5)
        self.assertLess(self.delivery_ratio('with', VICTIM), .5)

    def test2_root_drops_the_messages(self):
        """ > Are the messages forwarded by the malicious mote, then dropped by the root ? """
        self.assertEqual(self.count_logs('without', 0, "Rank error signaled"), 0)
        self.assertGreater(self.count_logs('with', 0, "Rank error signaled"), 0)


class TestJDaoFlood(AttackTestCase):
    """ 19. DAO flood """

    @classmethod
    def setUpClass(cls):
        # the malicious mote is at the end of a line, 3 hops away from the root
        cls.simulate('test-dao-flood', ['dao-flood'], 60, motes=[
            {'id': i, 'type': mote_type, 'x': 40 * i, 'y': 0, 'z': 0}
            for i, mote_type in enumerate(['root', 'sensor', 'sensor', 'malicious'])
        ])

    def test1_daos_are_forwarded_up_to_the_root(self):
        """ > Do all the motes on the path to the root receive the DAOs ? """
        for mote_id in (0, 1, 2):
            self.assertGreater(self.count_logs('with', mote_id, "Received a DAO"),
                               50 + self.count_logs('without', mote_id, "Received a DAO"))


class TestKDaoInduction(AttackTestCase):
    """ 20. DAO induction attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-dao-induction', ['decreased-rank', 'dao-induction'], 120)

    def test1_victim_sends_more_daos(self):
        """ > Does the child of the malicious mote keep sending DAOs, and only this one ? """
        self.assertGreater(self.count_logs('with', VICTIM, "Sending a DAO"),
                           2 * self.count_logs('without', VICTIM, "Sending a DAO"))
        self.assertLess(self.count_logs('with', RELAY, "Sending a DAO"),
                        self.count_logs('with', VICTIM, "Sending a DAO"))


class TestLDropDao(AttackTestCase):
    """ 21. DAO dropping attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-drop-dao', ['decreased-rank', 'drop-dao'], 90)

    def test1_replies_are_lost(self):
        """ > Are the replies to the mote behind the malicious one lost, and only these ? """
        self.assertGreater(self.replies_ratio('without', VICTIM), .5)
        self.assertGreater(self.replies_ratio('with', RELAY), .5)
        self.assertLess(self.replies_ratio('with', VICTIM), .5)

    def test2_messages_are_delivered(self):
        """ > Does the root still receive the messages of all the motes ? """
        for mote_id in (RELAY, VICTIM):
            self.assertGreater(self.delivery_ratio('with', mote_id), .5)


class TestMLocalRepair(AttackTestCase):
    """ 22. Local repair attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-local-repair', ['decreased-rank', 'local-repair'], 120)

    def test1_routes_are_repaired_repeatedly(self):
        """ > Does the malicious mote keep repairing its routes ? """
        self.assertGreater(self.count_logs('with', 3, "Starting a local instance repair"), 5)

    def test2_victim_sends_more_daos(self):
        """ > Does its child have to send its DAOs again each time ? """
        self.assertGreater(self.count_logs('with', VICTIM, "Sending a DAO"),
                           3 + self.count_logs('without', VICTIM, "Sending a DAO"))


class TestNWorstParent(AttackTestCase):
    """ 23. Worst parent attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-worst-parent', ['worst-parent'], 90)

    def test1_malicious_mote_leaves_the_root(self):
        """ > Does the malicious mote leave the root, which is its best parent, for another mote ? """
        self.assertEqual(self.count_logs('with', RELAY, "used to be fe80::c30c:0:0:0"), 0)
        self.assertGreater(self.count_logs('with', 3, "used to be fe80::c30c:0:0:0"), 0)


class TestODaoInconsistency(AttackTestCase):
    """ 24. DAO inconsistency attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-dao-inconsistency', ['decreased-rank', 'dao-inconsistency'], 90)

    def test1_replies_are_lost(self):
        """ > Are the replies to the mote behind the malicious one lost, and only these ? """
        self.assertGreater(self.replies_ratio('without', VICTIM), .5)
        self.assertGreater(self.replies_ratio('with', RELAY), .5)
        self.assertLess(self.replies_ratio('with', VICTIM), .5)
        self.assertGreater(self.delivery_ratio('with', VICTIM), .5)

    def test2_root_is_asked_to_remove_the_route(self):
        """ > Does the root receive an error for each of these replies ? """
        self.assertLessEqual(self.count_logs('without', 0, "No-Path DAO received"), 1)
        self.assertGreater(self.count_logs('with', 0, "No-Path DAO received"), 2)


class TestPReplayDio(AttackTestCase):
    """ 25. Routing information replay attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-replay-dio', ['replay-dio'], 90)

    def test1_victim_chooses_a_mote_out_of_its_range(self):
        """ > Does the victim choose the root as its parent though it is out of its range ? """
        parent = "rpl_set_preferred_parent fe80::c30c:0:0:0 "
        self.assertEqual(self.count_logs('without', VICTIM, parent), 0)
        self.assertGreater(self.count_logs('with', VICTIM, parent), 0)


class TestQSybil(AttackTestCase):
    """ 26. Sybil attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-sybil', ['sybil'], 60)

    def test1_neighbors_answer_to_fake_motes(self):
        """ > Do the neighbors of the malicious mote keep adding fake neighbors and answering to them ? """
        for message in ("Neighbor added", "Sending unicast-DIO"):
            counts = {sim: sum(self.count_logs(sim, i, message) for i in (0, RELAY, VICTIM)) for sim in ('without', 'with')}
            self.assertGreater(counts['with'], counts['without'] + 40)


class TestRRogueRoot(AttackTestCase):
    """ 27. Rogue root attack """

    @classmethod
    def setUpClass(cls):
        cls.simulate('test-rogue-root', [], 90, mtype_malicious='root')

    def test1_victim_joins_the_wrong_dodag(self):
        """ > Does the victim join the DODAG of the malicious mote ? """
        self.assertGreater(self.count_logs('with', VICTIM, "Preferred DAG fd00::c30c:0:0:3"), 0)

    def test2_root_does_not_receive_the_messages(self):
        """ > Does the real root not receive its messages anymore ? """
        self.assertGreater(self.delivery_ratio('without', VICTIM), .5)
        self.assertLess(self.delivery_ratio('with', VICTIM), .5)
