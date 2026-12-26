# -*- coding: utf-8 -*-
import argparse
import fcntl
import os
import shlex
import signal
import sys
from getpass import getuser
from inspect import cleandoc, signature
from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.history import FileHistory
from prompt_toolkit.patch_stdout import patch_stdout
from prompt_toolkit.styles import Style
from rich.console import Console
from rich.markup import escape
from rich.table import Table
from rich.text import Text
from socket import gethostname

from core.commands import COMMANDS
from core.common.helpers import std_input
from core.conf.constants import BANNER, HISTORY_FILE, LOCK_FILE
from core.conf.logconfig import LOG_LEVELS, logger, set_logging
from core.utils.tasks import FrameworkError, TaskManager, report_crash, set_task_manager


__all__ = [
    'main',
    'parse_arguments',
    'CommandCompleter',
    'FrameworkConsole',
]


BOOLEANS = {'true': True, 'yes': True, '1': True, 'false': False, 'no': False, '0': False}
# parameters that can only be input as [name]=[value]
FLAGS = ('ask', 'silent')
# parameters that are for internal use
INTERNAL = ('build', 'kwargs', 'self')
STATUS_STYLES = {'QUEUED': 'dim', 'RUNNING': 'cyan', 'SUCCESS': 'green', 'FAIL': 'bold red', 'KILLED': 'yellow'}


# *************************************** COMMAND LINE PARSING ****************************************
def get_parameters(func):
    """
    This function gets the parameters of a command that the user can input.

    :param func: the command
    :return: dictionary of the positional parameters, dictionary of those that need their name to be input
    """
    params = {n: p for n, p in signature(func).parameters.items() if n not in INTERNAL}
    return {n: p for n, p in params.items() if n not in FLAGS}, {n: p for n, p in params.items() if n in FLAGS}


def convert(name, value, to_type):
    """
    This function converts an input value to the type of its parameter.

    :param name: name of the parameter, for the error message
    :param value: input value
    :param to_type: type of the parameter
    :return: converted value
    """
    if to_type is bool:
        if value.lower() not in BOOLEANS:
            raise FrameworkError("Bad value for '{}': '{}' (should be true or false)".format(name, value))
        return BOOLEANS[value.lower()]
    if to_type is list:
        return [v.strip() for v in value.split(',') if v.strip()]
    try:
        return to_type(value)
    except ValueError:
        raise FrameworkError("Bad value for '{}': '{}' (should be a number)".format(name, value))


def parse_arguments(func, words):
    """
    This function parses the arguments of a command, e.g. "my-simulation duration=60 blocks=hello-flood".

    :param func: the command
    :param words: list of arguments
    :return: dictionary of arguments with their values
    """
    positional, flags = get_parameters(func)
    options = getattr(func, 'options', {})
    types = {n: str if p.default in (p.empty, None) else type(p.default) for n, p in dict(positional, **flags).items()}
    types.update({n: o.type for n, o in options.items()})
    remaining, arguments = [n for n in positional], {}
    for word in words:
        name, sep, value = word.partition('=')
        if not sep or not name.isidentifier():
            if len(remaining) == 0:
                raise FrameworkError("Unexpected argument: '{}'".format(word))
            name, value = remaining[0], word
        elif name not in types:
            raise FrameworkError("Unknown option: '{}'".format(name))
        if name in arguments:
            raise FrameworkError("'{}' is set more than once".format(name))
        if name in remaining:
            remaining.remove(name)
        arguments[name] = convert(name, value, types[name])
    missing = [n for n in remaining if positional[n].default is positional[n].empty]
    if len(missing) > 0:
        raise FrameworkError("Missing argument: {}".format(', '.join(missing)))
    return arguments


def split_line(line):
    """ Split an input line into words, handling the quotes. """
    try:
        return shlex.split(line)
    except ValueError as e:
        raise FrameworkError("Bad input: {}".format(e))


# ******************************************** COMPLETION *********************************************
class CommandCompleter(Completer):
    """
    This class completes the commands, their first argument and their options.

    :param commands: dictionary of commands
    """
    def __init__(self, commands):
        self.commands = commands

    def get_completions(self, document, complete_event):
        words = document.text_before_cursor.lstrip().split(' ')
        current, previous = words[-1], [w for w in words[:-1] if w]
        if len(previous) == 0:
            for name in sorted(self.commands):
                if name.startswith(current):
                    yield Completion(name, -len(current), display_meta=get_description(self.commands[name]))
            return
        func = self.commands.get(previous[0])
        if func is None:
            return
        options = getattr(func, 'options', {})
        name, sep, value = current.partition('=')
        if sep:
            choices = getattr(options.get(name), 'choices', None)
            value = value.split(',')[-1]
            for choice in self._get(choices):
                if choice.startswith(value):
                    yield Completion(choice, -len(value))
            return
        if len(previous) == 1:
            for choice in self._get(getattr(func, 'autocomplete', None)):
                if choice.startswith(current):
                    # e.g. a name with spaces must be read back as a single word
                    text = choice if shlex.split(choice.replace("'", " ")) == [choice] else shlex.quote(choice)
                    yield Completion(text, -len(current), display=choice)
        else:
            used = [w.partition('=')[0] for w in previous]
            for name, option in options.items():
                if name.startswith(current) and name not in used:
                    yield Completion(name + '=', -len(current), display_meta=option.description)

    @staticmethod
    def _get(choices):
        try:
            return [str(c) for c in (choices() if callable(choices) else choices or [])]
        except Exception as e:  # completing must never break the prompt
            logger.debug("Completion failed: {}".format(e))
            return []


# *********************************************** HELP ************************************************
def parse_docstring(func):
    """
    This function parses the docstring of a command.

    :param func: the command
    :return: description, dictionary of the parameters with their description
    """
    description, *params = cleandoc(func.__doc__ or '').split(':param ')
    parsed = {}
    for param in params:
        name, _, text = param.split(':return:')[0].partition(':')
        parsed[name.strip()] = ' '.join(text.split())
    return ' '.join(description.split()), parsed


def get_description(func):
    """ Get the first sentence of the description of a command. """
    return parse_docstring(func)[0].split('. ')[0].rstrip('.')


# ********************************************* CONSOLE ***********************************************
class FrameworkConsole(object):
    """
    Command processor for the RPL Attacks Framework.

    :param jobs: maximum number of tasks running at the same time
    """
    def __init__(self, jobs=1):
        self.jobs = jobs
        self.manager = None
        self.out = Console(highlight=False)
        self.last_words = []
        self.running = False
        self.history = FileHistory(HISTORY_FILE)
        self.commands = dict(COMMANDS)
        for name in ['help', 'loglevel', 'status', 'wait', 'kill', 'history', 'clear', 'exit']:
            method = getattr(self, 'do_' + name)
            method.__func__.category = 'Console'
            self.commands[name] = method
        self.do_help.__func__.autocomplete = lambda: sorted(self.commands)
        self.do_loglevel.__func__.autocomplete = [n for n in LOG_LEVELS]
        self.do_kill.__func__.autocomplete = lambda: ['all'] + [str(t) for t in self._active()]
        self.do_status.__func__.repeat = True

    # ************************************** EXECUTION **************************************
    def execute(self, words):
        """
        Execute a single command.

        :param words: name of the command, followed by its arguments
        :return: True if it succeeded (or if it was started in background) else False
        """
        name = words[0]
        try:
            if name not in self.commands:
                raise FrameworkError("Unknown command: '{}' (see 'help')".format(name))
            func = self.commands[name]
            func(**parse_arguments(func, words[1:]))
            return True
        except FrameworkError as e:
            logger.error(e)
        except KeyboardInterrupt:
            logger.warning("'{}' interrupted".format(name))
        except Exception as e:
            logger.error(report_crash(name, ' '.join(words[1:]), e))
        return False

    def execute_line(self, line):
        """ Execute an input line ; an empty one repeats the last command if this is relevant (e.g. status). """
        try:
            words = split_line(line)
        except FrameworkError as e:
            logger.error(e)
            return False
        if len(words) == 0:
            if len(self.last_words) == 0 or not getattr(self.commands.get(self.last_words[0]), 'repeat', False):
                return True
            words = self.last_words
        self.last_words = words
        return self.execute(words)

    def run(self):
        """
        Open the console. If the standard input is not a terminal, its lines are executed as a script.

        :return: exit code
        """
        # the lock is released by the system when the process ends, whatever the reason
        with open(LOCK_FILE, 'a+') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                lock.seek(0)
                logger.error("The console is already running in another terminal (PID: {})".format(lock.read().strip()))
                return 1
            lock.truncate(0)
            lock.write(str(os.getpid()))
            lock.flush()
            for signum in (signal.SIGHUP, signal.SIGTERM):
                signal.signal(signum, lambda n, _: sys.exit(128 + n))
            self.manager = TaskManager(self.jobs)
            set_task_manager(self.manager)
            self.running = True
            try:
                return self._interact() if sys.stdin.isatty() else self._run_script(sys.stdin)
            finally:
                self.manager.shutdown()
                set_task_manager(None)

    def _interact(self):
        self.do_clear()
        session = PromptSession(
            history=self.history,
            auto_suggest=AutoSuggestFromHistory(),
            completer=CommandCompleter(self.commands),
            complete_while_typing=False,
            bottom_toolbar=self._get_toolbar,
            refresh_interval=1,
            style=Style.from_dict({'user': 'ansimagenta', 'host': 'ansiblue', 'name': 'ansired', 'sep': 'ansicyan',
                                   'bottom-toolbar': 'noreverse ansibrightblack'}),
        )
        prompt = [('class:user', getuser()), ('class:sep', '@'), ('class:host', gethostname()), ('class:sep', ':'),
                  ('class:name', 'rpl-attacks'), ('class:sep', '>> ')]
        while self.running:
            try:
                # this displays the messages of the background tasks above the prompt
                with patch_stdout(raw=True):
                    line = session.prompt(prompt)
            except KeyboardInterrupt:  # CTRL+C clears the line
                continue
            except EOFError:  # CTRL+D
                line = 'exit'
            self.execute_line(line)
        return 0

    def _run_script(self, stream):
        success = True
        for line in stream:
            if line.strip() and not line.lstrip().startswith('#'):
                success &= self.execute_line(line)
            if not self.running:
                break
        self.manager.wait()
        return int(not success or len(self.manager.failed()) > 0)

    def _active(self):
        return [] if self.manager is None else self.manager.active()

    def _get_toolbar(self):
        active = self._active()
        if len(active) == 0:
            return " No running task"
        running = ['{} {}s'.format(t, int(t.duration)) for t in active if t.status == 'RUNNING']
        queued = len(active) - len(running)
        return ' Running: {}{}'.format(', '.join(running) or '-', ' | {} queued'.format(queued) if queued else '')

    # *************************************** COMMANDS **************************************
    def do_help(self, command=None):
        """
        Display the list of commands or the help of a command.

        :param command: name of the command
        """
        if command is None:
            table = Table(box=None, show_header=False, padding=(0, 2))
            table.add_column(style='cyan', no_wrap=True)
            table.add_column()
            for category in ['Experiments', 'Campaigns', 'Build', 'Information', 'Setup', 'Console']:
                table.add_row(Text(category, style='bold'), '')
                for name, func in self.commands.items():
                    if func.category == category:
                        table.add_row('  ' + name, Text(get_description(func)))
            self.out.print(table)
            self.out.print("\nType [cyan]help \\[command][/] for more information.")
            return
        if command not in self.commands:
            raise FrameworkError("Unknown command: '{}'".format(command))
        func = self.commands[command]
        description, docs = parse_docstring(func)
        positional, flags = get_parameters(func)
        options = getattr(func, 'options', {})
        usage = ['<{}>'.format(n) if p.default is p.empty else '[{}]'.format(n) for n, p in positional.items()]
        if len(flags) + len(options) > 0:
            usage.append('[option=value ...]')
        self.out.print(Text(description))
        self.out.print("\n[bold]Usage:[/] [cyan]{}[/] {}".format(command, escape(' '.join(usage))))
        rows = [(n, docs.get(n, ''), p.default) for n, p in positional.items()]
        rows_options = [(n, o.description, None) for n, o in options.items()] + \
                       [(n, docs.get(n, ''), p.default) for n, p in flags.items()]
        for title, params in [("Arguments", rows), ("Options", rows_options)]:
            if len(params) == 0:
                continue
            table = Table(box=None, show_header=False, padding=(0, 2))
            table.add_column(style='cyan', no_wrap=True)
            table.add_column()
            for name, text, default in params:
                if default not in (None, signature(func).empty):
                    text += ' [default: {}]'.format(str(default).lower() if isinstance(default, bool) else default)
                table.add_row(name, Text(text))
            self.out.print("\n[bold]{}:[/]".format(title))
            self.out.print(table)
        if getattr(func, 'examples', ()):
            self.out.print("\n[bold]Examples:[/]")
            for example in func.examples:
                self.out.print(Text('  {} {}'.format(command, example)))

    def do_loglevel(self, level='info'):
        """
        Change the log level.

        :param level: debug, info, warning or error
        """
        if level not in LOG_LEVELS:
            raise FrameworkError("Unknown log level: '{}' (should be {})".format(level, ', '.join(LOG_LEVELS)))
        set_logging(level)
        self.out.print("Log level set to {}".format(level))

    def do_status(self):
        """ Display the status of the background tasks. """
        tasks = [] if self.manager is None else self.manager.list()
        if len(tasks) == 0:
            self.out.print("No task")
            return
        table = Table('Task', 'Status', 'Time', 'Result', title='Background tasks')
        for task in tasks:
            table.add_row(Text(str(task)), Text(task.status, style=STATUS_STYLES[task.status]),
                          '{}s'.format(int(task.duration)), Text(task.result))
        self.out.print(table)

    def do_wait(self):
        """ Wait for the background tasks to finish (CTRL+C to stop waiting). """
        if self.manager is not None:
            self.manager.wait()

    def do_kill(self, task):
        """
        Kill a background task.

        :param task: name of the task, as displayed by 'status', or 'all'
        """
        matching = [t for t in self._active() if task in (str(t), 'all')]
        if len(matching) == 0:
            raise FrameworkError("Task '{}' does not exist or is not pending".format(task))
        for t in matching:
            self.manager.kill(t)

    def do_history(self):
        """ Display the last commands. """
        for line in [*self.history.load_history_strings()][:20][::-1]:
            self.out.print(Text('  ' + line))

    def do_clear(self):
        """ Clear the screen. """
        self.out.clear()
        if self.out.width >= max(len(line.rstrip()) for line in BANNER.split('\n')):
            self.out.print(Text('\n'.join(line.rstrip() for line in BANNER.split('\n')), style='cyan'))
        self.out.print("Type [cyan]help[/] to list the commands ; [cyan]TAB[/] completes them.\n")

    def do_exit(self):
        """ Exit the console (or CTRL+D). """
        active = self._active()
        if len(active) > 0 and sys.stdin.isatty():
            question = "{} task(s) still pending. Kill and exit ? (yes|no) [default: no] ".format(len(active))
            if std_input(question, 'yellow') != 'yes':
                return
        self.running = False


# ******************************************* ENTRY POINT *********************************************
def main():
    """
    This function either executes a single command, e.g. "python3 main.py make my-simulation", or opens the console.

    :return: exit code
    """
    parser = argparse.ArgumentParser(prog='main.py', description="RPL Attacks Framework",
                                     epilog="Without any command, the console is opened. See also: main.py help")
    parser.add_argument('-j', '--jobs', type=int, default=max(1, min(4, (os.cpu_count() or 1) // 2)),
                        help="maximum number of tasks running at the same time in the console [default: %(default)s]")
    parser.add_argument('-l', '--loglevel', choices=[n for n in LOG_LEVELS], default='info',
                        help="log level [default: %(default)s]")
    parser.add_argument('command', nargs='?', help="command to be executed")
    parser.add_argument('arguments', nargs=argparse.REMAINDER, help="arguments of the command")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("the number of jobs must be greater than 0")
    set_logging(args.loglevel)
    console = FrameworkConsole(args.jobs)
    if args.command is None:
        return console.run()
    return int(not console.execute([args.command] + args.arguments))
