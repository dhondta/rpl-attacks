# -*- coding: utf8 -*-
from functools import wraps
from inspect import Parameter, signature
from os import system
from os.path import abspath, commonpath, dirname, exists as path_exists, expanduser, join

from core.common.helpers import std_input
from core.conf.constants import EXPERIMENT_FOLDER
from core.conf.logconfig import logger
from core.utils.tasks import FrameworkError, get_task_manager, report_crash


__all__ = [
    'command',
    'expand_path',
    'stderr',
    'COMMANDS',
]


# registry of the commands, in order of definition ; it is used by the console and by the command line
COMMANDS = {}


def expand_path(name, into, ext=None):
    """
    This function expands the name of an experiment or campaign to its path.

    :param name: name, or absolute path
    :param into: folder for the names that are not absolute paths
    :param ext: extension to be appended if missing
    :return: absolute path ; it cannot be the folder of the experiments or one of its parents, e.g. for not removing
              all the experiments with "clean ."
    """
    path = abspath(expanduser(join(into, str(name))))
    if commonpath([path, abspath(EXPERIMENT_FOLDER)]) == path:
        raise FrameworkError("Bad name: '{}'".format(name))
    return path if ext is None or path.endswith('.' + ext) else path + '.' + ext


def command(category, autocomplete=None, examples=(), options=None, expand=None, exists=None, not_exists=None,
            start_msg=None, background=False, exclusive=False, requires_sudo=False, repeat=False):
    """
    This decorator registers a function as a command of the framework and handles the mechanisms that commands have in
     common. The original function is available with the attribute '__wrapped__'.

    :param category: category, for the help
    :param autocomplete: list of choices for the first argument, or a function that returns it
    :param examples: list of usage examples
    :param options: dictionary of the options that can be input as [name]=[value], in addition to the arguments
    :param expand: tuple with the name of an argument to be expanded to a path and a dictionary with keys 'into' (the
                    folder), 'ext' (optional, the extension to be appended if missing) and 'new_arg' (optional, the
                    name of a new argument for the path ; if not set, the value of the argument is replaced)
    :param exists: tuple with the name of an argument whose path is checked for existence and a dictionary with keys
                    'loglvl' and 'msg' (message to be logged if it exists ; the command stops if 'loglvl' is 'error'),
                    'on_boolean' (the name of the argument telling if a confirmation is to be asked) and 'confirm' (the
                    related question)
    :param not_exists: same structure as for 'exists' but handling non-existence instead
    :param start_msg: message to be logged when the command starts
    :param background: if a task manager is set, the command is executed in background
    :param exclusive: the command cannot be executed while there are tasks in background
    :param requires_sudo: ask for the privileges before starting
    :param repeat: an empty line in the console repeats the command
    """
    def decorator(f):
        sig = signature(f)
        name = f.__name__

        @wraps(f)
        def wrapper(*args, **kwargs):
            manager = get_task_manager()
            try:
                bound = sig.bind(*args, **kwargs)
            except TypeError as e:
                raise FrameworkError("{}: {}".format(name, e))
            bound.apply_defaults()
            values = {}
            for param in sig.parameters.values():
                if param.kind is Parameter.VAR_KEYWORD:
                    values.update(bound.arguments[param.name])
                else:
                    values[param.name] = bound.arguments[param.name]

            def text(msg):
                return msg[0].format(*[values.get(a) for a in msg[1:]]) if isinstance(msg, tuple) else msg

            if manager is not None:
                pending = manager.active(None if exclusive else values.get('name'))
                if len(pending) > 0 and (exclusive or 'name' in values):
                    raise FrameworkError("A task is still pending ({})".format(pending[0]))
            if expand is not None:
                arg, attrs = expand
                path = expand_path(values[arg], attrs['into'], attrs.get('ext'))
                values[attrs.get('new_arg', arg)] = path
                values.setdefault('path', dirname(path))
            for check, expected in [(exists, True), (not_exists, False)]:
                if check is None:
                    continue
                arg, attrs = check
                if path_exists(values[arg]) is not expected:
                    continue
                if attrs.get('loglvl') == 'error':
                    raise FrameworkError(text(attrs['msg']).strip(' >'))
                if 'msg' in attrs and not values.get('silent'):
                    getattr(logger, attrs['loglvl'])(text(attrs['msg']).strip(' >'))
                if values.get(attrs.get('on_boolean')) and std_input(attrs['confirm'], 'yellow') != 'yes':
                    logger.info("Cancelled")
                    return
            if requires_sudo and system('sudo true') != 0:
                raise FrameworkError("This command requires privileges")
            if start_msg is not None and not values.get('silent'):
                logger.info(text(start_msg))
            if background and manager is not None:
                manager.submit(name, values['name'], values)
                return
            try:
                result = f(**values)
            except FrameworkError:
                raise
            except Exception as e:
                raise FrameworkError(report_crash(name, values.get('name'), e)) from e
            if result and not values.get('silent'):
                logger.info(result)

        wrapper.background = background
        wrapper.category, wrapper.autocomplete, wrapper.examples = category, autocomplete, examples
        wrapper.options, wrapper.repeat = options or {}, repeat
        COMMANDS[name] = wrapper
        return wrapper
    return decorator


def stderr(f):
    """
    This simple decorator redirects stderr of a command to its output, checks for the return code and, if this is an
     error, logs the filtered output before raising an exception.

    :param f: the decorated function
    :return: the wrapper
    """
    @wraps(f)
    def wrapper(cmd, *args, **kwargs):
        if f.__name__ == 'local':
            kwargs['capture'] = True
        out = f(cmd + ' 2>&1', *args, **kwargs)
        if out is not None and out.return_code != 0:
            filtered = []
            for line in out.split('\n'):
                if any([line.startswith(s) for s in ['cp ', 'mkdir ', '  CC', '  AR']]) or 'warning' in line:
                    continue
                filtered.append(line)
            logger.critical("Command '{}' returned error code {} with the following error:\n"
                            .format(cmd, out.return_code) + '\n'.join(filtered))
            raise Exception("Command '{}' failed.".format(cmd))
    return wrapper
