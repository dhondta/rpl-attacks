# -*- coding: utf8 -*-
import subprocess
from contextlib import contextmanager
from os import getcwd
from os.path import expanduser, join


__all__ = [
    'hide',
    'lcd',
    'local',
    'settings',
    'CommandError',
]


_state = {'cwd': None, 'quiet': False, 'warn_only': False}


class CommandError(Exception):
    """ Raised when a command fails, unless executed with settings(warn_only=True). """


class CommandOutput(str):
    """ Output of a command, with its return code as an attribute. """
    return_code = 0


@contextmanager
def _override(**kwargs):
    backup = dict(_state)
    _state.update(kwargs)
    try:
        yield
    finally:
        _state.update(backup)


def hide(*args):
    """ Context manager that hides the output of commands. """
    return _override(quiet=True)


def lcd(path):
    """ Context manager that changes the working directory of commands ; these can be nested. """
    return _override(cwd=join(_state['cwd'] or getcwd(), expanduser(path)))


@contextmanager
def settings(*managers, **kwargs):
    """
    Context manager that combines other ones and sets options.

    :param managers: other context managers, e.g. hide(...)
    :param kwargs: options ; 'warn_only' does not raise an exception when a command fails
    """
    if len(managers) > 0:
        with managers[0]:
            with settings(*managers[1:], **kwargs):
                yield
    else:
        with _override(**kwargs):
            yield


def local(command, capture=False):
    """
    This function executes a shell command on the local machine.

    :param command: command line
    :param capture: return the standard output of the command instead of displaying it
    :return: output of the command (empty if not captured), with its return code as an attribute
    """
    stdout = subprocess.PIPE if capture else subprocess.DEVNULL if _state['quiet'] else None
    stderr = subprocess.DEVNULL if _state['quiet'] else None
    p = subprocess.run(command, shell=True, cwd=_state['cwd'], stdout=stdout, stderr=stderr)
    output = CommandOutput((p.stdout or b'').decode('utf-8', 'replace').strip())
    output.return_code = p.returncode
    if p.returncode != 0 and not _state['warn_only']:
        raise CommandError("Command '{}' returned error code {}".format(command, p.returncode))
    return output
