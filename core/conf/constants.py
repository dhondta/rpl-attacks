# -*- coding: utf8 -*-
from collections import OrderedDict
try:  # for Python2
    import ConfigParser as configparser
except ImportError:  # for Python3
    import configparser
from os import makedirs
from os.path import abspath, dirname, exists, expanduser, join, pardir


__all__ = [
    'APP_RECEIVED',
    'APP_REPLY_RECEIVED',
    'APP_REPLY_SENT',
    'APP_SENT',
    'BANNER',
    'CONTIKI_FILES',
    'CONTIKI_FOLDER',
    'COOJA_FOLDER',
    'CRASH_REPORT_DATA',
    'DEFAULTS',
    'DOCSERVER_PORT',
    'EXPERIMENT_FOLDER',
    'EXPERIMENT_STRUCTURE',
    'FRAMEWORK_FOLDER',
    'HISTORY_FILE',
    'LOCK_FILE',
    'PLATFORMS',
    'REPORT_THEME',
    'RPL_FOLDER',
    'SHORTCUT_RPLA',
    'SHORTCUT_COOJA',
    'TEMPLATES',
    'TEMPLATES_FOLDER',
]


# configuration parsing and main constants setting
confparser = configparser.ConfigParser()
confparser.read(expanduser('~/.rpl-attacks.conf'))
try:
    CONTIKI_FOLDER = abspath(expanduser(confparser.get("RPL Attacks Framework Configuration", "contiki_folder")))
except (configparser.NoOptionError, configparser.NoSectionError):
    CONTIKI_FOLDER = expanduser('~/contiki-ng')
COOJA_FOLDER = join(CONTIKI_FOLDER, "tools", "cooja")
try:
    EXPERIMENT_FOLDER = abspath(expanduser(confparser.get("RPL Attacks Framework Configuration", "experiments_folder")))
except (configparser.NoOptionError, configparser.NoSectionError):
    EXPERIMENT_FOLDER = expanduser('~/Experiments')
del confparser
if not exists(EXPERIMENT_FOLDER):
    makedirs(EXPERIMENT_FOLDER)
FRAMEWORK_FOLDER = join(dirname(__file__), pardir, pardir)
TEMPLATES_FOLDER = join(FRAMEWORK_FOLDER, "templates")
LOCK_FILE = join(EXPERIMENT_FOLDER, '.rpl-attacks.lock')
HISTORY_FILE = expanduser('~/.rpl-attacks.history')

# Path to the RPL library that the building blocks modify, relative to Contiki-NG's folder
RPL_FOLDER = join("os", "net", "routing", "rpl-classic")

# List of files and folders for copying a minimal part of Contiki-NG to an experiment folder for compiling a custom
#  malicious mote ('{}' is the target, '-' excludes an item from the content of its folder)
CONTIKI_FILES = [
    "os",
    "arch/dev",
    "arch/cpu/msp430",
    "arch/platform/{}",
    "Makefile.dir-variables",
    "Makefile.embedded",
    "Makefile.help",
    "Makefile.identify-target",
    "Makefile.include",
    "Makefile.tools",
    "tools",
    "-tools/cooja",
]

# Mote platforms that Cooja can emulate for the simulations
PLATFORMS = ['sky', 'z1']

# Messages that the motes log when sending and receiving application data (see the 'echo' motes)
APP_SENT = "Client sending to "
APP_RECEIVED = "Server received: "
APP_REPLY_SENT = "Responding with message: "
APP_REPLY_RECEIVED = "Response from the server: "

# simulation default parameters
MIN_DIST_BETWEEN_MOTES = 20.0
MAX_DIST_BETWEEN_MOTES = 50.0
DEFAULTS = {
    "area-square-side": 200.0,
    "building-blocks": [],
    "duration": 600,
    "external-library": None,
    "goal": "",
    "transmission-range": MAX_DIST_BETWEEN_MOTES,
    "interference-range": None,  # set to 2 * transmission_range at parameter validation
    "minimum-distance-from-root": MIN_DIST_BETWEEN_MOTES,
    "notes": "",
    "number-motes": 10,
    "number-malicious-motes": 1,
    "repeat": 1,
    "target": "z1",
    "malicious-target": None,
    "title": "Default title",
    "root": "dummy",
    "sensor": "dummy",
    "type": "sensor",
    "debug": True,
    "energest": False,
    "wsn-generation-algorithm": "quadrants",
}

# Note: Cooja simulation file must be the last key in the following ordered dictionary
TEMPLATES = OrderedDict([
    ("report.md", {}),
    ("motes/Makefile", {"contiki": CONTIKI_FOLDER}),
    ("motes/project-conf.h", {}),
    ("motes/root.c", {}),
    ("motes/sensor.c", {}),
    ("motes/malicious.c", {}),
    ("Makefile", {"contiki": CONTIKI_FOLDER}),
    ("script.js", {}),
    ("simulation.csc", {
        "random_seed": "generate",
        "success_ratio_tx": 1.0,
        "success_ratio_rx": 1.0,
        "mote_types": [
            {"name": "root", "description": "DODAG root"},
            {"name": "sensor", "description": "Normal sensor"},
            {"name": "malicious", "description": "Malicious node"},
        ],
    }),
])

EXPERIMENT_STRUCTURE = {
    "simulation.conf": False,
    "report.md": False,
    "with-malicious": {
        "Makefile": False,
        "simulation.csc": False,
        "script.js": False,
        "data": {},
        "motes": {
            "Makefile": False,
            "project-conf.h": False,
            "root.*": False,
            "sensor.*": False,
            "malicious.*": False,
        },
        "results": {"*": True},
    },
    "without-malicious": {
        "Makefile": False,
        "simulation.csc": False,
        "script.js": False,
        "data": {},
        "motes": {
            "root.*": False,
            "sensor.*": False,
        },
        "results": {"*": True},
    },
}

BANNER = r"""   ___  ___  __     ___  __  __           __          ____                                   __
  / _ \/ _ \/ /    / _ |/ /_/ /____ _____/ /__ ___   / __/______ ___ _  ___ _    _____  ____/ /__
 / , _/ ___/ /__  / __ / __/ __/ _ \/ __/  '_/(_-<  / _// __/ _ \/  ' \/ -_) |/|/ / _ \/ __/  '_/
/_/|_/_/  /____/ /_/ |_\__/\__/\_,_/\__/_/\_\/___/ /_/ /_/  \_,_/_/_/_/\__/|__,__/\___/_/ /_/\_\.
                                                                                                 """

# Desktop shortcuts
SHORTCUT_RPLA = """[Desktop Entry]
Comment=Framework for building attack simulations and motes against the Contiki-NG implementation of RPL
Terminal=true
Name=RPL Attacks Framework
Path={path}
Exec=python3 main.py
Type=Application
Icon={path}/src/rpla-icon.png
"""

SHORTCUT_COOJA = """[Desktop Entry]
Encoding=UTF-8
Version=1.0
Type=Application
Name=Cooja: The Contiki-NG Network Simulator
Icon={path}/src/cooja-icon.png
Exec=java -Xmx1024m --enable-native-access=ALL-UNNAMED -jar %s --contiki=%s
StartupNotify=false
StartupWMClass=org-contikios-cooja-Cooja
OnlyShowIn=Unity;
X-UnityGenerated=true
""" % (join(COOJA_FOLDER, "build", "libs", "cooja.jar"), CONTIKI_FOLDER)

# PDF report CSS theme
REPORT_THEME = join(TEMPLATES_FOLDER, "report", "default.css")

# Crash report parameters
CRASH_REPORT_DATA = (
    "RPL ATTACKS FRAMEWORK - CRASH REPORT",
    EXPERIMENT_FOLDER,
    "crash-report",
)

# Documentation server parameters
DOCSERVER_PORT = 8123
