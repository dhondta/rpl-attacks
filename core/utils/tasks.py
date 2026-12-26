# -*- coding: utf8 -*-
import logging
import multiprocessing
import os
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from core.common.helpers import make_crash_report
from core.conf.constants import CRASH_REPORT_DATA
from core.conf.logconfig import logger


__all__ = [
    'get_task_manager',
    'report_crash',
    'set_task_manager',
    'FrameworkError',
    'TaskManager',
]


class FrameworkError(Exception):
    """ Expected error, e.g. a bad argument ; only its message is displayed and no crash report is made. """


def report_crash(command, name, error):
    """
    This function makes a crash report for the exception being handled.

    :return: message about the error
    """
    make_crash_report({"Class": error.__class__.__name__,
                       "At time": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
                       "For task": "{}[{}]".format(name, command)}, *CRASH_REPORT_DATA)
    return "{}: {} (see the crash report in {})".format(error.__class__.__name__, error, CRASH_REPORT_DATA[1])


# ******************************************* WORKER PROCESS *******************************************
class _ForwardHandler(logging.Handler):
    """ Logging handler that sends the messages to the parent process, which owns the terminal. """
    def __init__(self, connection):
        super().__init__()
        self.connection = connection

    def emit(self, record):
        self.connection.send(('log', record.levelno, record.getMessage()))


def _work(connection, command, kwargs, level):
    """
    This function executes a command in a dedicated process.

    :param connection: pipe to the parent process, for the messages and the result
    :param command: name of the command
    :param kwargs: arguments of the command
    :param level: log level
    """
    # with its own session, this process and all those it starts (e.g. Cooja) can be killed at once, and do not receive
    #  the CTRL+C's of the terminal
    os.setsid()
    null = os.open(os.devnull, os.O_RDWR)
    for fd in range(3):
        os.dup2(null, fd)
    logger.handlers = [_ForwardHandler(connection)]
    logger.setLevel(level)
    try:
        from core.commands import COMMANDS
        result = 'SUCCESS', str(COMMANDS[command].__wrapped__(**kwargs) or '')
    except FrameworkError as e:
        result = 'FAIL', str(e)
    except Exception as e:
        result = 'FAIL', report_crash(command, kwargs.get('name'), e)
    connection.send(('result', ) + result)


# ******************************************* TASK MANAGEMENT ******************************************
class Task(object):
    """
    This class holds the state of a command executed in background.

    :param command: name of the command
    :param name: name of the experiment
    :param kwargs: arguments of the command
    """
    def __init__(self, command, name, kwargs):
        self.command, self.name, self.kwargs = command, name, kwargs
        self.status, self.result = 'QUEUED', ''
        self.started = self.ended = self.process = None
        self.killed = False
        self.done = threading.Event()

    def __str__(self):
        return '{}[{}]'.format(self.name, self.command)

    @property
    def active(self):
        return not self.done.is_set()

    @property
    def duration(self):
        return 0 if self.started is None else (self.ended or time.monotonic()) - self.started


class TaskManager(object):
    """
    This class executes commands in background, each in its own process.

    :param jobs: maximum number of tasks running at the same time
    """
    def __init__(self, jobs):
        self.jobs = jobs
        self.tasks = {}
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=jobs)
        # 'fork' is not safe here as this process has multiple threads
        self._context = multiprocessing.get_context('spawn')

    def active(self, name=None):
        """ List the queued and running tasks, eventually only those of the given experiment. """
        with self._lock:
            return [t for t in self.tasks.values() if t.active and name in (None, t.name)]

    def list(self):
        """ List all the tasks. """
        with self._lock:
            return [*self.tasks.values()]

    def failed(self):
        """ List the tasks that did not succeed. """
        with self._lock:
            return [t for t in self.tasks.values() if not t.active and t.status != 'SUCCESS']

    def submit(self, command, name, kwargs):
        """ Queue a command ; there can only be one active task per experiment. """
        with self._lock:
            if self.active(name):
                raise FrameworkError("A task is still pending on this experiment ({})".format(self.active(name)[0]))
            task = Task(command, name, kwargs)
            self.tasks.pop(str(task), None)  # so that the new task comes last
            self.tasks[str(task)] = task
            self._executor.submit(self._execute, task)
        return task

    def wait(self):
        """ Wait for all the tasks to finish. """
        for task in self.active():
            task.done.wait()

    def kill(self, task):
        """ Kill a task, with all the processes it started. """
        with self._lock:
            if not task.active or task.killed:
                return
            task.killed = True
            if task.process is None:  # not started yet
                self._finish(task, 'KILLED', '')
                return
            self._signal(task, signal.SIGTERM)
        # if this was not enough
        timer = threading.Timer(5, lambda: task.active and self._signal(task, signal.SIGKILL))
        timer.daemon = True
        timer.start()

    def shutdown(self):
        """ Kill the remaining tasks and release the resources. """
        for task in self.active():
            self.kill(task)
        self.wait()
        self._executor.shutdown()

    def _execute(self, task):
        """ Start the process of a task and follow it until it ends ; this runs in a thread of the executor. """
        status, result = 'FAIL', "The process ended unexpectedly"
        try:
            receiver, sender = self._context.Pipe(duplex=False)
            with self._lock:
                if task.killed:
                    return
                process = self._context.Process(target=_work, args=(sender, task.command, task.kwargs, logger.level))
                process.start()
                task.process, task.status, task.started = process, 'RUNNING', time.monotonic()
            sender.close()  # from now on, only the process holds it ; hence, EOFError is raised when it ends
            ended = False
            while not ended:
                try:
                    message = receiver.recv()
                except (EOFError, OSError):
                    # clean up the processes it may have left, before joining it so that its PID cannot be reused
                    self._signal(task, signal.SIGKILL)
                    break
                if message[0] == 'log':
                    logger.log(message[1], "%s %s", task, message[2].strip())
                else:
                    (status, result), ended = message[1:], True
            task.process.join()
        except Exception as e:
            status, result = 'FAIL', "{}: {}".format(e.__class__.__name__, e)
        finally:
            with self._lock:
                if task.active:
                    self._finish(task, 'KILLED' if task.killed else status, '' if task.killed else result)

    @staticmethod
    def _finish(task, status, result):
        task.ended = time.monotonic()
        task.status, task.result = status, result
        task.kwargs = None
        logger.log(logging.ERROR if status == 'FAIL' else logging.INFO, "%s %s%s", task, status,
                   ': ' + result if result else '')
        task.done.set()

    @staticmethod
    def _signal(task, signum):
        try:
            os.killpg(task.process.pid, signum)
        except ProcessLookupError:  # already ended or not started enough to have its own process group
            try:
                os.kill(task.process.pid, signum)
            except ProcessLookupError:
                pass


_manager = None


def get_task_manager():
    """ Get the current task manager ; if None, commands are executed directly. """
    return _manager


def set_task_manager(manager):
    global _manager
    _manager = manager
