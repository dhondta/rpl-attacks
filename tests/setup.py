#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sh
import unittest
from os.path import exists, expanduser, join
from tempfile import TemporaryDirectory

from core.commands import config
from core.common.helpers import copy_folder
from core.conf.constants import CONTIKI_FOLDER, RPL_FOLDER
from core.conf.install import check_contiki, check_cooja
from core.utils.rpla import apply_replacements, get_building_blocks, get_constants_and_replacements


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
