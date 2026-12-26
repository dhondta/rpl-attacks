# -*- coding: utf8 -*-
from os.path import exists, join

from core.conf.constants import CONTIKI_FOLDER, COOJA_FOLDER, RPL_FOLDER


__all__ = [
    'check_contiki',
    'check_cooja',
]


def check_contiki(contiki_dir=CONTIKI_FOLDER):
    """
    This function checks that the given folder holds Contiki-NG, and not e.g. the former Contiki OS.

    :param contiki_dir: Contiki-NG's directory
    :return: True if this is Contiki-NG else False
    """
    return exists(join(contiki_dir, RPL_FOLDER, 'rpl.c'))


def check_cooja(cooja_dir=COOJA_FOLDER):
    """
    This function checks if Cooja is already built.

    :param cooja_dir: Cooja's directory
    :return: True if the JAR of Cooja exists else False
    """
    return exists(join(cooja_dir, 'build', 'libs', 'cooja.jar'))
