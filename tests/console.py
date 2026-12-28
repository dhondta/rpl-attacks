#!/usr/bin/env python
# -*- coding: utf-8 -*-
import unittest
from os.path import exists, join
from prompt_toolkit.document import Document
from subprocess import run
from time import monotonic, sleep

from core.commands import COMMANDS, clean, make
from core.conf.constants import EXPERIMENT_FOLDER
from core.console import CommandCompleter, FrameworkConsole, parse_arguments
from core.utils.decorators import expand_path
from core.utils.helpers import read_config
from core.utils.tasks import FrameworkError, TaskManager, set_task_manager


SIM = 'test-console-simulation'


class Test8Arguments(unittest.TestCase):
    """ 8. Parsing and completion of the commands """

    def test1_arguments_are_converted(self):
        """ > Are the arguments converted to the right types ? """
        self.assertEqual(parse_arguments(COMMANDS['make'], ['sim', 'n=5', 'debug=false', 'blocks=a,b', 'title=x=1']),
                         {'name': 'sim', 'n': 5, 'debug': False, 'blocks': ['a', 'b'], 'title': 'x=1'})
        self.assertEqual(parse_arguments(COMMANDS['cooja'], ['sim', 'false']), {'name': 'sim', 'with_malicious': False})

    def test2_bad_arguments_are_refused(self):
        """ > Are bad arguments refused ? """
        for words in [[], ['sim', 'other'], ['sim', 'unknown=1'], ['sim', 'n=a'], ['sim', 'debug=2'], ['sim', 'name=x']]:
            with self.assertRaises(FrameworkError):
                parse_arguments(COMMANDS['make'], words)

    def test3_completion(self):
        """ > Are commands, options and values completed ? """
        completer = CommandCompleter(FrameworkConsole().commands)
        for text, expected in [('sta', 'status'), ('list camp', 'campaigns'), ('make sim dur', 'duration='),
                               ('make sim target=s', 'sky'), ('make sim blocks=hello-flood,incr', 'increased-version')]:
            self.assertEqual([c.text for c in completer.get_completions(Document(text), None)], [expected])

    def test4_experiments_folder_is_protected(self):
        """ > Are names that designate the whole folder of experiments refused ? """
        self.assertEqual(expand_path('sim', EXPERIMENT_FOLDER), join(EXPERIMENT_FOLDER, 'sim'))
        for name in ['.', '', '..', 'x/..', EXPERIMENT_FOLDER]:
            with self.assertRaises(FrameworkError):
                expand_path(name, EXPERIMENT_FOLDER)


class Test9BackgroundTasks(unittest.TestCase):
    """ 9. Background tasks """

    @classmethod
    def setUpClass(cls):
        cls.manager = TaskManager(1)
        set_task_manager(cls.manager)

    @classmethod
    def tearDownClass(cls):
        cls.manager.shutdown()
        set_task_manager(None)
        for name in [SIM, SIM + '2']:
            if exists(join(EXPERIMENT_FOLDER, name)):
                clean(name, ask=False, silent=True)

    def test1_task_succeeds(self):
        """ > Is an experiment made in background, with its options ? """
        make(SIM, ask=False, silent=True, n=5, duration=42)
        with self.assertRaises(FrameworkError):  # already a task on this experiment
            clean(SIM, ask=False)
        self.manager.wait()
        self.assertEqual([t.status for t in self.manager.list()], ['SUCCESS'])
        config = read_config(join(EXPERIMENT_FOLDER, SIM))
        self.assertEqual((config['n'], config['duration']), (5, 42))

    def test2_tasks_are_killed(self):
        """ > Are running and queued tasks killed, with their processes ? """
        make(SIM, ask=False, silent=True)
        make(SIM + '2', ask=False, silent=True)
        running, queued = self.manager.active()
        path = join(EXPERIMENT_FOLDER, SIM, 'with-malicious', 'motes')
        deadline = monotonic() + 30
        while run(['pgrep', '-f', 'make .*' + path], capture_output=True).returncode != 0 and monotonic() < deadline:
            sleep(.05)
        self.assertEqual((running.status, queued.status), ('RUNNING', 'QUEUED'))
        self.manager.kill(queued)
        self.manager.kill(running)
        self.manager.wait()
        self.assertEqual((running.status, queued.status), ('KILLED', 'KILLED'))
        self.assertNotEqual(run(['pgrep', '-f', path], capture_output=True).returncode, 0)
