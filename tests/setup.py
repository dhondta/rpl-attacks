#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sh
import unittest
from itertools import combinations
from os.path import exists, expanduser, join
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.commands import config
from core.common.helpers import copy_folder
from core.conf.constants import CONTIKI_FOLDER, RPL_FOLDER
from core.conf.install import check_contiki, check_cooja
from core.utils.rpla import apply_replacements, get_building_blocks, get_constants_and_replacements
from core.utils.tasks import FrameworkError


class Test1Config(unittest.TestCase):
    """ 1. Config file creation """

    config_file = expanduser('~/.rpl-attacks.conf')
    backup = config_file + '.backup'

    @classmethod
    def setUpClass(cls):
        if exists(cls.config_file):
            sh.mv(cls.config_file, cls.backup)
        config(silent=True)

    @classmethod
    def tearDownClass(cls):
        if exists(cls.backup):
            sh.mv(cls.backup, cls.config_file)

    def test1_config_file_is_correctly_formatted(self):
        """ > Is the configuration file correctly formatted ? """
        contiki_folder, experiments_folder = '', ''
        with open(self.config_file) as f:
            for line in f.readlines():
                if line.startswith('contiki_folder'):
                    contiki_folder = line
                elif line.startswith('experiments_folder'):
                    experiments_folder = line
        self.assertIn('contiki_folder = ', contiki_folder)
        self.assertIn('experiments_folder = ', experiments_folder)


class Test2ContikiSetup(unittest.TestCase):
    """ 2. Contiki-NG and Cooja setup """

    def test1_contiki_ng_found(self):
        """ > Is the configured folder the one of Contiki-NG ? """
        self.assertTrue(check_contiki())

    def test2_cooja_built(self):
        """ > Is Cooja built ? """
        self.assertTrue(check_cooja())

    def test3_building_blocks_apply(self):
        """ > Do the building blocks match the source code of RPL Classic ? """
        for name in get_building_blocks():
            constants, replacements = get_constants_and_replacements([name])
            with TemporaryDirectory() as tmp:
                copy_folder(join(CONTIKI_FOLDER, RPL_FOLDER), tmp)
                apply_replacements(join(tmp, 'rpl-classic'), replacements)  # raises an error if a line is not found


class TestEBuildingBlocks(unittest.TestCase):
    """ 14. Combination of building blocks """

    BLOCKS = {
        'three-lines': {'rpl.c': [['a', '1'], ['b', '2'], ['c', None]], 'RPL_CONF_X': 1},
        'other-line': {'rpl.c': ['d', '4'], 'RPL_CONF_Y': 2},
        'same-line': {'rpl.c': ['b', '5']},
        'same-constant': {'RPL_CONF_X': 3},
        'same-values': {'rpl.c': ['b', '2'], 'RPL_CONF_X': 1},
    }

    def combine(self, *blocks):
        with patch('core.utils.rpla.get_building_blocks', return_value=self.BLOCKS):
            return get_constants_and_replacements(blocks)

    def test1_same_file(self):
        """ > Are all the lines of the same file replaced, whatever the order of the building blocks ? """
        lines = self.BLOCKS['three-lines']['rpl.c']
        self.assertEqual(self.combine('three-lines', 'other-line'),
                         ({'RPL_CONF_X': 1, 'RPL_CONF_Y': 2}, {'rpl.c': lines + [['d', '4']]}))
        self.assertEqual(self.combine('other-line', 'three-lines')[1], {'rpl.c': [['d', '4']] + lines})

    def test2_conflicts(self):
        """ > Are the building blocks in conflict reported ? """
        for other in ('same-line', 'same-constant'):
            for blocks in (('three-lines', other), (other, 'three-lines')):
                with self.assertRaises(FrameworkError) as e:
                    self.combine(*blocks)
                for block in blocks:
                    self.assertIn(block, str(e.exception))

    def test3_duplicates(self):
        """ > Are identical changes only made once ? """
        expected = self.combine('three-lines')
        self.assertEqual(self.combine('three-lines', 'three-lines'), expected)
        self.assertEqual(self.combine('three-lines', 'same-values'), expected)

    def test4_available_building_blocks(self):
        """ > Can the available building blocks be combined, except those dropping messages ? """
        conflicts = []
        for blocks in combinations(get_building_blocks(), 2):
            try:
                _, replacements = get_constants_and_replacements(blocks)
            except FrameworkError:
                conflicts.append(set(blocks))
                continue
            with TemporaryDirectory() as tmp:
                copy_folder(join(CONTIKI_FOLDER, RPL_FOLDER), tmp)
                apply_replacements(join(tmp, 'rpl-classic'), replacements)  # raises an error if a line is not found
        self.assertEqual(conflicts, [{'drop-messages', 'selective-forwarding'}])
