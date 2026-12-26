#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys


if __name__ == '__main__':
    from core.console import main  # not at the top, as the background tasks import this file too
    sys.exit(main())
