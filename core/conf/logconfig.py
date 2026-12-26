# -*- coding: utf8 -*-
import logging
from rich.console import Console
from rich.logging import RichHandler


__all__ = [
    'logger',
    'set_logging',
    'LOG_LEVELS',
    'HIDDEN_ALL',
]


LOG_LEVELS = {
    'debug': logging.DEBUG,
    'info': logging.INFO,
    'warning': logging.WARNING,
    'error': logging.ERROR,
}

# lists of outputs to be hidden when running commands
HIDDEN_ALL = ['warnings', 'stdout', 'stderr', 'running']


# application logger ; Console(stderr=True) looks sys.stderr up at each message, hence messages logged while the prompt is
#  displayed go above it (see prompt_toolkit's patch_stdout)
logger = logging.getLogger('rpla')
logger.propagate = False
logger.addHandler(RichHandler(console=Console(stderr=True), show_path=False, log_time_format='%H:%M:%S'))

# only keep the errors of the modules used for running commands, for the drawings and for the reports
for _name in ['sh', 'PIL', 'matplotlib', 'fontTools', 'weasyprint', 'py.warnings']:
    logging.getLogger(_name).setLevel(logging.ERROR)
logging.captureWarnings(True)


def set_logging(lvl='info'):
    """
    This function sets the log level of the framework.

    :param lvl: name of the level (see LOG_LEVELS) or its value
    :return: True if the level is valid else False
    """
    lvl = LOG_LEVELS.get(lvl, lvl)
    if lvl not in LOG_LEVELS.values():
        return False
    logger.setLevel(lvl)
    return True


set_logging()
