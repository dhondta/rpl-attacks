#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys

from core.console import FrameworkConsole


if __name__ == '__main__':
    console = FrameworkConsole(parallel=False)
    # either run a single command, e.g. "python3 main.py make my-simulation", or open the console
    if len(sys.argv) > 1:
        console.onecmd(' '.join(sys.argv[1:]))
    else:
        console.cmdloop()
