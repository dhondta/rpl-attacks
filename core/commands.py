# -*- coding: utf8 -*-
from collections import namedtuple
from os import chmod
from os.path import abspath, basename, dirname, exists, expanduser, join, split, splitext
from rich.console import Console
from rich.table import Table
from rich.text import Text
from sys import executable
from time import sleep

from core import *


reuse_bin_path = None


# Options of the 'make' command, with their equivalent in campaign files (section and key) ; 'choices' is for completion
Option = namedtuple('Option', ['section', 'key', 'type', 'description', 'choices'], defaults=(None, ))
MAKE_OPTIONS = {
    'n': Option('simulation', 'number-motes', int, "number of sensors (excluding the root and malicious motes)"),
    'n_malicious': Option('malicious', 'number-malicious-motes', int, "number of malicious motes"),
    'duration': Option('simulation', 'duration', int, "simulation duration in seconds"),
    'title': Option('simulation', 'title', str, "simulation title"),
    'goal': Option('simulation', 'goal', str, "simulation goal"),
    'notes': Option('simulation', 'notes', str, "simulation notes"),
    'debug': Option('simulation', 'debug', bool, "log the debug messages of RPL", lambda: ['true', 'false']),
    'energest': Option('simulation', 'energest', bool, "measure the CPU and low-power time of the motes",
                       lambda: ['true', 'false']),
    'target': Option('simulation', 'target', str, "platform of the motes", lambda: get_available_platforms()),
    'mtype_root': Option('simulation', 'root', str, "root mote type", lambda: list_mote_types('root')),
    'mtype_sensor': Option('simulation', 'sensor', str, "sensor mote type", lambda: list_mote_types('sensor')),
    'min_range': Option('simulation', 'minimum-distance-from-root', float, "minimum distance from the root"),
    'tx_range': Option('simulation', 'transmission-range', float, "transmission range"),
    'int_range': Option('simulation', 'interference-range', float, "interference range"),
    'area_side': Option('simulation', 'area-square-side', float, "side of the square area of the WSN"),
    'wsn_gen_algo': Option('simulation', 'wsn-generation-algorithm', str, "WSN topology generation algorithm",
                           lambda: list_wsn_gen_algorithms()),
    'mtype_malicious': Option('malicious', 'type', str, "malicious mote type", lambda: list_mote_types('malicious')),
    'malicious_target': Option('malicious', 'target', str, "platform of the malicious mote",
                               lambda: get_available_platforms()),
    'blocks': Option('malicious', 'building-blocks', list, "comma-separated list of building blocks",
                     lambda: sorted(get_building_blocks())),
    'ext_lib': Option('malicious', 'external-library', str, "external RPL library for the malicious mote"),
}


def for_each(func, names, **kwargs):
    """
    This function applies a command to multiple experiments ; a failure does not prevent from handling the next ones.

    :param func: the command
    :param names: list of experiments, or dictionary of experiments with their parameters
    :param kwargs: keyword-arguments that are common to all the experiments
    """
    failed = []
    for name in sorted(names):
        try:
            func(name, **dict(names[name] if isinstance(names, dict) else {}, **kwargs))
        except FrameworkError as e:
            logger.error("{}: {}".format(name, e))
            failed.append(name)
    if len(failed) > 0:
        raise FrameworkError("'{}' failed for: {}".format(func.__name__, ', '.join(failed)))


# ****************************** TASKS ON INDIVIDUAL EXPERIMENT ******************************
@command('Build', autocomplete=lambda: list_experiments(),
         examples=["my-simulation"],
         expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
         not_exists=('path', {'loglvl': 'error', 'msg': (" > Experiment '{}' does not exist !", 'name')}),
         exists=('path', {'on_boolean': 'ask', 'confirm': "Before continuing, please check that your hardware is"
                                                          " plugged.\n Are you ready ? (yes|no) [default: no] "}),
         start_msg=("BUILDING MALICIOUS MOTE BASED ON EXPERIMENT '{}'", 'name'),
         requires_sudo=True)
def build(name, ask=True, **kwargs):
    """
    Build the malicious mote to its target hardware.

    :param name: experiment name (or absolute path to experiment)
    :param ask: ask confirmation
    :param path: expanded path of the experiment (dynamically filled in through 'command' decorator with 'expand')
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    def is_device_present():
        with settings(hide(*HIDDEN_ALL), warn_only=True):
            return local("if [ -c /dev/ttyUSB0 ]; then echo 'ok'; else echo 'nok'; fi", capture=True) == 'ok'

    counter, interval = 0.0, 0.5
    while not is_device_present():
        sleep(interval)
        counter += interval
        if counter % 5 == 0:
            logger.warning("Waiting for mote to be detected...")
        elif counter >= 120:
            raise FrameworkError("Something failed with the mote ; check that it mounts to /dev/ttyUSB0")
    remake.__wrapped__(name, build=True, **kwargs)  # not in background, as sudo may require the terminal
    return "Mote built on /dev/ttyUSB0"


@command('Experiments', autocomplete=lambda: list_experiments(check=False),
         examples=["my-simulation"],
         expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
         not_exists=('path', {'loglvl': 'error', 'msg': (" > Experiment '{}' does not exist !", 'name')}),
         exists=('path', {'on_boolean': 'ask', 'confirm': "Are you sure ? (yes|no) [default: no] "}),
         start_msg=("CLEANING EXPERIMENT '{}'", 'name'))
def clean(name, ask=True, **kwargs):
    """
    Remove an experiment.

    :param name: experiment name (or absolute path to experiment)
    :param ask: ask confirmation
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    logger.debug(" > Cleaning folder...")
    remove_folder(kwargs['path'])
    return "Cleaned"


@command('Experiments', autocomplete=lambda: list_experiments(),
         examples=["my-simulation true"],
         expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
         not_exists=('path', {'loglvl': 'error', 'msg': (" > Experiment '{}' does not exist !", 'name')}),
         start_msg=("STARTING COOJA WITH EXPERIMENT '{}'", 'name'))
def cooja(name, with_malicious=True, **kwargs):
    """
    Start an experiment in Cooja with/without the malicious mote and updates the experiment if motes' positions
     were changed.

    :param name: experiment name
    :param with_malicious: use the simulation WITH the malicious mote or not
    :param path: expanded path of the experiment (dynamically filled in through 'command' decorator with 'expand')
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    sim_path = join(kwargs['path'], 'with{}-malicious'.format(['out', ''][with_malicious is True]))
    motes_before = get_motes_from_simulation(join(sim_path, 'simulation.csc'), as_dictionary=True)
    with hide(*HIDDEN_ALL):
        with lcd(sim_path):
            local("make cooja CONTIKI={}".format(CONTIKI_FOLDER))
    motes_after = get_motes_from_simulation(join(sim_path, 'simulation.csc'), as_dictionary=True)
    # if there was a change, update the other simulation in this experiment
    if len(set(motes_before.items()) & set(motes_after.items())) > 0:
        other_sim_path = join(kwargs['path'], 'with{}-malicious'.format(['', 'out'][with_malicious is True]))
        set_motes_to_simulation(join(other_sim_path, 'simulation.csc'), motes_after)
    # if this experiment is part of a campaign, update this
    config = read_config(kwargs['path'])
    campaign = config.get('campaign')
    if campaign is not None:
        for experiment in get_experiments(campaign):
            if experiment in ['BASE', name]:
                continue
            exp_path = join(EXPERIMENT_FOLDER, experiment)
            motes = motes_after
            # with another number of malicious motes, these have other positions ; hence, only update the other motes
            if read_config(exp_path).get('n_malicious', 1) != config.get('n_malicious', 1):
                motes = {i: position for i, position in motes_after.items() if i <= config['n']}
            set_motes_to_simulation(join(exp_path, 'with-malicious', 'simulation.csc'), motes)
            set_motes_to_simulation(join(exp_path, 'without-malicious', 'simulation.csc'), motes)


@command(
    'Experiments',
    autocomplete=lambda: list_experiments(),
    examples=["my-simulation", "my-simulation target=z1 blocks=hello-flood"],
    expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
    exists=('path', {'loglvl': 'warning', 'msg': (" > Experiment '{}' already exists !", 'name'),
                     'on_boolean': 'ask', 'confirm': "Proceed anyway ? (yes|no) [default: no] "}),
    start_msg=("CREATING EXPERIMENT '{}'", 'name'),
    background=True,
    options=MAKE_OPTIONS,
)
def make(name, ask=True, **kwargs):
    """
    Make a new experiment.

    :param name: experiment name (or absolute path to experiment)
    :param ask: ask confirmation
    :param path: expanded path of the experiment (dynamically filled in through 'command' decorator with 'expand')
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    global reuse_bin_path
    path = kwargs['path']
    if not check_contiki():
        raise FrameworkError("Contiki-NG not found at '{}' ; see command 'config'".format(CONTIKI_FOLDER))
    logger.debug(" > Validating parameters...")
    for option in [o for o in kwargs if o in MAKE_OPTIONS]:
        section, key = MAKE_OPTIONS[option][:2]
        kwargs[section] = dict(kwargs.get(section) or {}, **{key: kwargs.pop(option)})
    params = validated_parameters(kwargs)
    ext_lib = params.get("ext_lib")
    if ext_lib and not exists(ext_lib):
        raise FrameworkError("External library does not exist !")
    get_constants_and_replacements(params["blocks"])  # raises an error before removing anything if there is a conflict
    logger.debug(" > Creating simulation...")
    # create experiment's directories
    check_structure(path, create=True, remove=True)
    templates = get_path(path, 'templates', create=True)
    get_path(templates, 'motes', create=True)
    # select the right malicious mote template and duplicate the simulation file
    copy_files((TEMPLATES_FOLDER, 'experiment'), templates,
               ('motes/{}.c'.format(params["mtype_root"]), 'motes/root.c'),
               ('motes/{}.c'.format(params["mtype_sensor"]), 'motes/sensor.c'),
               ('motes/{}.c'.format(params["mtype_malicious"]), 'motes/malicious.c'),
               'motes/energest-log.c', 'motes/Makefile', 'motes/project-conf.h', 'Makefile', 'simulation.csc', 'script.js', 'report.md')
    params["app_messages"] = logs_application_messages(join(templates, 'motes'))
    params["app_replies"] = logs_application_replies(join(templates, 'motes'))
    # create experiment's files from templates then clean the templates folder
    replacements = render_templates(path, **params)
    # then clean the temporary folder with templates
    remove_folder(templates)
    # move the report.md file (rendered in each simulation folder) to the experiment folder
    move_files(join(path, 'with-malicious'), path, 'report.md')
    remove_files(join(path, 'without-malicious'), 'report.md')
    # now, write the config file without the list of motes
    del params['motes']
    write_config(path, params)
    # now compile
    with settings(hide(*HIDDEN_ALL), warn_only=True):
        with_malicious = join(path, 'with-malicious', 'motes')
        without_malicious = join(path, 'without-malicious', 'motes')
        contiki = join(with_malicious, split(CONTIKI_FOLDER)[-1])
        contiki_rpl = join(contiki, RPL_FOLDER)
        # copy a reduced version of Contiki-NG where the building blocks can modify the RPL library
        copy_folder(CONTIKI_FOLDER, with_malicious,
                    includes=get_contiki_includes(params["target"], params["malicious_target"]))
        with lcd(with_malicious):
            # first, compile root and sensor mote types
            croot, csensor = 'root.{}'.format(params["target"]), 'sensor.{}'.format(params["target"])
            if reuse_bin_path is None or reuse_bin_path == with_malicious:
                logger.debug(" > Making '{}'...".format(croot))
                stderr(local)("make {} CONTIKI={} TARGET={}".format(croot, contiki, params["target"]), capture=True)
                logger.debug(" > Making '{}'...".format(csensor))
                stderr(local)("make {} CONTIKI={} TARGET={}".format(csensor, contiki, params["target"]), capture=True)
                copy_files(join(with_malicious, 'build', params["target"]), without_malicious, croot, csensor)
                # after compiling, clean artifacts
                remove_folder(join(with_malicious, 'build'))
                remove_files(with_malicious, 'root.c', 'sensor.c')
            else:
                copy_files(reuse_bin_path, without_malicious, croot, csensor)
            # second, handle the malicious mote compilation
            malicious = 'malicious.{}'.format(params["malicious_target"])
            if ext_lib is not None:
                remove_folder(contiki_rpl)
                copy_folder(ext_lib, contiki_rpl)
            apply_replacements(contiki_rpl, replacements)
            logger.debug(" > Making '{}'...".format(malicious))
            stderr(local)("make {} CONTIKI={} TARGET={} MALICIOUS=1"
                          .format(malicious, contiki, params["malicious_target"]), capture=True)
            copy_files(join(with_malicious, 'build', params["malicious_target"]), with_malicious, malicious)
            # clean the compilation artifacts and copy compiled root and sensor motes
            remove_folder(join(with_malicious, 'build'))
            copy_files(without_malicious, with_malicious, croot, csensor)
            # finally, remove compilation sources
            remove_files(with_malicious, 'malicious.c', 'energest-log.c')
            remove_folder(contiki)
    return "Experiment folder made"


@command(
    'Experiments',
    autocomplete=lambda: list_experiments(),
    examples=["my-simulation"],
    expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
    not_exists=('path', {'loglvl': 'error', 'msg': (" > Experiment '{}' does not exist !", 'name')}),
    start_msg=("REMAKING MALICIOUS MOTE FOR EXPERIMENT '{}'", 'name'),
    background=True,
)
def remake(name, build=False, **kwargs):
    """
    Remake the malicious mote of an experiment.
     (meaning that it lets all simulation's files unchanged except ./motes/malicious.[target])

    :param name: experiment name
    :param path: expanded path of the experiment (dynamically filled in through 'command' decorator with 'expand')
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    path = kwargs['path']
    logger.debug(" > Retrieving parameters...")
    params = read_config(path)
    ext_lib = params.get("ext_lib")
    if ext_lib and not exists(ext_lib):
        raise FrameworkError("External library does not exist !")
    get_constants_and_replacements(params["blocks"])  # raises an error if there is a conflict
    logger.debug(" > Recompiling malicious mote...")
    # remove former compiled malicious mote and prepare the template
    templates = get_path(path, 'templates', create=True)
    get_path(templates, 'motes', create=True)
    copy_files((TEMPLATES_FOLDER, 'experiment'), templates,
               ('motes/{}.c'.format(params["mtype_malicious"]), 'motes/malicious.c'),
               'motes/energest-log.c', 'motes/project-conf.h')
    # recreate malicious C file from template and clean the temporary template
    replacements = render_templates(path, only_malicious=True, **params)
    # then clean the temporary folder with templates
    remove_folder(templates)
    # now recompile
    with settings(hide(*HIDDEN_ALL), warn_only=True):
        with_malicious = join(path, 'with-malicious', 'motes')
        without_malicious = join(path, 'without-malicious', 'motes')
        contiki = join(with_malicious, split(CONTIKI_FOLDER)[-1])
        contiki_rpl = join(contiki, RPL_FOLDER)
        with lcd(with_malicious):
            malicious = 'malicious.{}'.format(params["malicious_target"])
            croot, csensor = 'root.{}'.format(params["target"]), 'sensor.{}'.format(params["target"])
            # handle the malicious mote recompilation
            copy_folder(CONTIKI_FOLDER, with_malicious, includes=get_contiki_includes(params["malicious_target"]))
            if ext_lib is not None:
                remove_folder(contiki_rpl)
                copy_folder(ext_lib, contiki_rpl)
            apply_replacements(contiki_rpl, replacements)
            if build:
                logger.debug(" > Building '{}'...".format(malicious))
                stderr(local)("make {} CONTIKI={} TARGET={} MALICIOUS=1"
                              .format(malicious, contiki, params["malicious_target"]))
                stderr(local)("sudo env PATH=\"$PATH\" make malicious.upload CONTIKI={} TARGET={} MALICIOUS=1"
                              .format(contiki, params["malicious_target"]))
                build = get_path(path, 'build', create=True)
                move_files(with_malicious, build, 'tmpimage.ihex', 'malicious.ihex')
                copy_files(join(with_malicious, 'build', params["malicious_target"]), build, malicious)
            else:
                logger.debug(" > Making '{}'...".format(malicious))
                stderr(local)("make {} CONTIKI={} TARGET={} MALICIOUS=1"
                              .format(malicious, contiki, params["malicious_target"]), capture=True)
            copy_files(join(with_malicious, 'build', params["malicious_target"]), with_malicious, malicious)
            remove_folder(join(with_malicious, 'build'))
            remove_files(with_malicious, 'malicious.c', 'energest-log.c')
            copy_files(without_malicious, with_malicious, croot, csensor)
            remove_folder(contiki)
    return "Experiment folder remade"


@command('Experiments', autocomplete=lambda: list_experiments(),
         examples=["my-simulation"],
         expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
         not_exists=('path', {'loglvl': 'error', 'msg': (" > Experiment '{}' does not exist !", 'name')}),
         start_msg=("MAKING PDF REPORT OF EXPERIMENT '{}'", 'name'))
def report(name, theme=REPORT_THEME, silent=False, **kwargs):
    """
    Make the PDF report of an experiment using a given CSS theme.

    :param name: experiment name
    :param theme: path to a CSS theme
    :param silent: run command silently
    :param path: expanded path of the experiment (dynamically filled in through 'command' decorator with 'expand')
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    path = kwargs['path']
    if split(theme)[0] == '':
        theme = join(dirname(REPORT_THEME), theme)
    if not exists(theme):
        logger.warning("The given CSS theme does not exist ; using default.")
        theme = REPORT_THEME
    generate_report(path, theme)
    return "Report created in experiment folder"


@command(
    'Experiments',
    autocomplete=lambda: list_experiments(),
    examples=["my-simulation"],
    expand=('name', {'new_arg': 'path', 'into': EXPERIMENT_FOLDER}),
    not_exists=('path', {'loglvl': 'error', 'msg': (" > Experiment '{}' does not exist !", 'name')}),
    start_msg=("PROCESSING EXPERIMENT '{}'", 'name'),
    background=True,
)
def run(name, **kwargs):
    """
    Run an experiment.

    :param name: experiment name
    :param path: expanded path of the experiment (dynamically filled in through 'command' decorator with 'expand')
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    path = kwargs['path']
    check_structure(path, remove=True)
    with settings(hide(*HIDDEN_ALL), warn_only=True):
        for sim in ["without", "with"]:
            sim_path = join(path, "{}-malicious".format(sim))
            results = join(sim_path, 'results')
            # the Makefile is in the folder of the simulation ('sim_path')
            logger.debug(" > Running simulation {} the malicious mote...".format(sim))
            with lcd(sim_path):
                output = local("make run CONTIKI={} 2>&1".format(CONTIKI_FOLDER), capture=True)
            if output.return_code != 0:
                logger.error('Cooja error:\n' + '\n'.join(output.split('\n')[-30:]))
                logger.warning("Cooja failed to execute ; 'run' interrupted (no parsing done)")
                raise Exception("Cooja failed to execute")
            # once the execution is over, start the parsing functions to derive the results
            parsing_chain(sim_path, logger)
            move_files(sim_path, results, 'COOJA.testlog')
        # finally, generate the PDF report
        generate_report(path, REPORT_THEME)
    return "Both Cooja executions succeeded"


# ****************************** COMMANDS ON SIMULATION CAMPAIGN ******************************
@command('Campaigns', autocomplete=lambda: list_campaigns(),
         examples=["my-simulation-campaign"],
         expand=('exp_file', {'into': EXPERIMENT_FOLDER, 'ext': 'json'}),
         not_exists=('exp_file', {'loglvl': 'error',
                                  'msg': (" > Experiment campaign '{}' does not exist !", 'exp_file')}))
def clean_all(exp_file, **kwargs):
    """
    Remove the experiments of a campaign.

    :param exp_file: experiments JSON filename or basename (absolute or relative path ; if no path provided,
                     the JSON file is searched in the experiments folder)
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    experiments = [n for n in get_experiments(exp_file) if n != 'BASE' and exists(join(EXPERIMENT_FOLDER, n))]
    for_each(clean, experiments, ask=False, silent=kwargs.get('silent', False))


@command('Campaigns', autocomplete=lambda: list_campaigns(),
         examples=["my-simulation-campaign"],
         expand=('exp_file', {'into': EXPERIMENT_FOLDER, 'ext': 'json'}),
         exists=('exp_file', {'on_boolean': 'ask', 'confirm': "Are you sure ? (yes|no) [default: no] "}),
         start_msg=("REMOVING EXPERIMENT CAMPAIGN AT '{}'", 'exp_file'))
def drop(exp_file, ask=True, **kwargs):
    """
    Remove a campaign of experiments.

    :param exp_file: experiments JSON filename or basename (absolute or relative path ; if no path provided,
                     the JSON file is searched in the experiments folder)
    :param ask: ask confirmation
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    remove_files(EXPERIMENT_FOLDER, exp_file)


@command('Campaigns', autocomplete=lambda: list_campaigns(),
         examples=["my-simulation-campaign"],
         expand=('exp_file', {'into': EXPERIMENT_FOLDER, 'ext': 'json'}),
         not_exists=('exp_file', {'loglvl': 'error',
                                  'msg': (" > Experiment campaign '{}' does not exist !", 'exp_file')}))
def make_all(exp_file, **kwargs):
    """
    Make a campaign of experiments.

    :param exp_file: experiments JSON filename or basename (absolute or relative path ; if no path provided,
                     the JSON file is searched in the experiments folder)
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    clean_all(exp_file, silent=True)
    experiments = get_experiments(exp_file, silent=True)
    sim_json, motes = None, None
    # if a simulation named 'BASE' is present, use it as a template simulation for all the other simulations
    if 'BASE' in experiments.keys():
        experiments['BASE']['silent'] = True
        sim_json = dict(experiments['BASE']['simulation'])
        wsn_gen = eval(sim_json.get('wsn-generation-algorithm', DEFAULTS['wsn-generation-algorithm']))
        motes = wsn_gen(defaults=DEFAULTS, **validated_parameters(experiments['BASE']))
        # the malicious motes are placed for each experiment, as their number can be different
        motes = [m for m in motes if m['type'] != 'malicious']
        del experiments['BASE']
    for name, params in sorted(experiments.items(), key=lambda x: x[0]):
        params['campaign'] = splitext(basename(exp_file))[0]
        if sim_json is not None:
            params.setdefault('simulation', {})
            for k, v in sim_json.items():
                if k not in params['simulation'].keys():
                    params['simulation'][k] = v
            params['motes'] = motes
    for_each(make, experiments, ask=False)


@command('Campaigns', autocomplete=lambda: list_campaigns(),
         examples=["my-simulation-campaign"],
         expand=('exp_file', {'into': EXPERIMENT_FOLDER, 'ext': 'json'}),
         exists=('exp_file', {'loglvl': 'warning', 'msg': (" > Experiment campaign '{}' already exists !", 'exp_file'),
                              'on_boolean': 'ask', 'confirm': "Overwrite ? (yes|no) [default: no] "}),
         start_msg=("CREATING NEW EXPERIMENT CAMPAIGN AT '{}'", 'exp_file'))
def prepare(exp_file, ask=True, **kwargs):
    """
    Create a campaign of experiments from a template.

    :param exp_file: experiments JSON filename or basename (absolute or relative path ; if no path provided,
                     the JSON file is searched in the experiments folder)
    :param ask: ask confirmation
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    render_campaign(exp_file)


@command('Campaigns', autocomplete=lambda: list_campaigns(),
         examples=["my-simulation-campaign"],
         expand=('exp_file', {'into': EXPERIMENT_FOLDER, 'ext': 'json'}),
         not_exists=('exp_file', {'loglvl': 'error',
                                  'msg': (" > Experiment campaign '{}' does not exist !", 'exp_file')}))
def remake_all(exp_file, **kwargs):
    """
    Remake a campaign of experiments (that is, rebuild the malicious for each experiment).

    :param exp_file: experiments JSON filename or basename (absolute or relative path ; if no path provided,
                     the JSON file is searched in the experiments folder)
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    for_each(remake, [n for n in get_experiments(exp_file) if n != 'BASE'])


@command('Campaigns', autocomplete=lambda: list_campaigns(),
         examples=["my-simulation-campaign"],
         expand=('exp_file', {'into': EXPERIMENT_FOLDER, 'ext': 'json'}),
         not_exists=('exp_file', {'loglvl': 'error',
                                  'msg': (" > Experiment campaign '{}' does not exist !", 'exp_file')}))
def run_all(exp_file, **kwargs):
    """
    Run a campaign of experiments.

    :param exp_file: experiments JSON filename or basename (absolute or relative path ; if no path provided,
                     the JSON file is searched in the experiments folder)
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    for_each(run, [n for n in get_experiments(exp_file) if n != 'BASE'])


# ************************************** INFORMATION COMMANDS *************************************
@command('Information', autocomplete=["campaigns", "experiments", "wsn-generation-algorithms"],
         examples=["experiments", "campaigns", "wsn-generation-algorithms"],
         repeat=True)
def list(item_type, **kwargs):
    """
    List all available items of a specified type.

    :param item_type: experiments, campaigns or wsn-generation-algorithms
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    getters = {
        'experiments': list_experiments,
        'campaigns': list_campaigns,
        'wsn-generation-algorithms': list_wsn_gen_algorithms,
    }
    if item_type not in getters:
        raise FrameworkError("Bad type of item ; should be one of: {}".format(', '.join(getters)))
    table = Table('Name', title='Available {}'.format(item_type.replace('-', ' ').replace('wsn', 'WSN')))
    for item in getters[item_type]():
        table.add_row(Text(item))
    Console().print(table)


# ***************************************** SETUP COMMANDS ****************************************
@command('Setup', exclusive=True, examples=["/opt/contiki-ng", "~/contiki-ng ~/Documents/experiments"],
         start_msg="CREATING CONFIGURATION FILE AT '~/.rpl-attacks.conf'")
def config(contiki_folder='~/contiki-ng', experiments_folder='~/Experiments', silent=False, **kwargs):
    """
    Create a new configuration file at ~/.rpl-attacks.conf.

    :param contiki_folder: Contiki-NG folder
    :param experiments_folder: experiments folder
    :param silent: run command silently
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    get_path(experiments_folder, create=True)
    with open(expanduser('~/.rpl-attacks.conf'), 'w+') as f:
        f.write('[RPL Attacks Framework Configuration]\n')
        f.write('contiki_folder = {}\n'.format(contiki_folder))
        f.write('experiments_folder = {}\n'.format(experiments_folder))
    if not silent:
        logger.info("Restart the console for using the new configuration")


@command('Setup', exclusive=True, start_msg="TESTING THE FRAMEWORK")
def test(**kwargs):
    """
    Run framework's tests.

    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    with settings(warn_only=True):
        with lcd(FRAMEWORK_FOLDER):
            if local("{} -m unittest -v tests".format(executable)).return_code != 0:
                raise FrameworkError("Some tests failed")


@command('Setup', exclusive=True, start_msg="SETTING UP OF THE FRAMEWORK")
def setup(silent=False, **kwargs):
    """
    Setup the framework.

    :param silent: run command silently
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    if not check_contiki():
        raise FrameworkError("Contiki-NG not found at '{}' ; see command 'config'".format(CONTIKI_FOLDER))
    # build Cooja ; it is a Git submodule of Contiki-NG and is used as is
    if not exists(join(COOJA_FOLDER, 'gradlew')):
        logger.debug(" > Getting Cooja...")
        with lcd(CONTIKI_FOLDER):
            stderr(local)('git submodule update --init tools/cooja')
    if not check_cooja():
        logger.debug(" > Building Cooja...")
        with lcd(COOJA_FOLDER):
            stderr(local)('./gradlew --no-daemon jar')
    else:
        logger.debug(" > Cooja is up-to-date")
    # create desktop shortcuts for the framework and the Cooja simulator
    desktop = expanduser('~/Desktop')
    if not exists(desktop):
        return
    for name, filename, content in [("RPLA", 'rpl-attacks-framework.desktop', SHORTCUT_RPLA),
                                    ("Cooja", 'cooja-simulator.desktop', SHORTCUT_COOJA)]:
        shortcut = join(desktop, filename)
        if exists(shortcut):
            logger.debug(" > Desktop shortcut for {} already exists".format(name))
            continue
        with open(shortcut, 'w') as f:
            f.write(content.format(path=abspath(FRAMEWORK_FOLDER)))
        chmod(shortcut, int('775', 8))
        with settings(hide(*HIDDEN_ALL), warn_only=True):  # (automatically trust the new shortcut on Ubuntu)
            local('gio set {} "metadata::trusted" yes'.format(shortcut))
        logger.debug(" > Desktop shortcut for {} created".format(name))


@command('Setup', exclusive=True, start_msg="UPDATING CONTIKI-NG AND RPL ATTACKS FRAMEWORK")
def update(silent=False, **kwargs):
    """
    Update Contiki-NG and RPL Attacks Framework. Only fast-forward updates of the current branches are made, so that
     local changes are never lost.

    :param silent: run command silently
    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    updated = []
    for folder, repository in zip([CONTIKI_FOLDER, FRAMEWORK_FOLDER], ["Contiki-NG", "RPL Attacks Framework"]):
        with settings(hide(*HIDDEN_ALL), warn_only=True):
            with lcd(folder):
                if local('git fetch').return_code != 0:
                    logger.error("Update of {} failed ; please check your network and proxy settings".format(repository))
                    continue
                behind = local('git rev-list --count HEAD..@{u}', capture=True)
                if behind.return_code != 0:
                    logger.warning("{} is not on a branch that follows a remote one ; not updated".format(repository))
                    continue
                if behind == '0':
                    logger.debug(" > {} already up-to-date".format(repository))
                    continue
                if not silent and std_input("Update {} ? (yes|no) [default: no] ".format(repository), 'yellow') != 'yes':
                    continue
                if local('git merge --ff-only @{u}').return_code != 0:
                    logger.error("{} has local changes that prevent from updating it".format(repository))
                    continue
                if repository == "Contiki-NG":
                    local('git submodule update --init tools/cooja')
                    remove_folder(join(COOJA_FOLDER, 'build'))  # this forces rebuilding Cooja
                else:
                    local('{} -m pip install -r requirements.txt'.format(executable))
                updated.append(repository)
                logger.debug(" > {} updated".format(repository))
    if "Contiki-NG" in updated:
        setup(silent=silent)
    if "RPL Attacks Framework" in updated and not silent:
        logger.warning("Restarting the framework...")
        restart()


@command('Information', start_msg="CHECKING VERSIONS")
def versions(**kwargs):
    """
    Check versions of Contiki-NG and RPL Attacks Framework.

    :param kwargs: simulation keyword arguments (see the documentation for more information)
    """
    with settings(hide(*HIDDEN_ALL), warn_only=True):
        for folder, repository in [(CONTIKI_FOLDER, "Contiki-NG"), (FRAMEWORK_FOLDER, "RPL Attacks Framework")]:
            with lcd(folder):
                version = local('git --git-dir .git describe --tags --always', capture=True)
            # e.g. the Docker image does not include the Git repository of the framework
            logger.info("{}: {}".format(repository, version or "unknown (not a Git repository)"))


# **************************************** MAGICAL COMMANDS ***************************************
@command('Campaigns', start_msg="STARTING THE DEMO")
def demo(**kwargs):
    """
    Prepare the example campaign 'rpl-attacks.json' contained in the 'examples' folder of the framework.
    """
    logger.debug(" > Copying 'rpl-attacks.json' to the experiments folder...")
    copy_files((FRAMEWORK_FOLDER, 'examples'), EXPERIMENT_FOLDER, 'rpl-attacks.json')
    logger.debug(" > Making all simulations of 'rpl-attacks.json'...")
    make_all('rpl-attacks')
    if get_task_manager() is not None:
        logger.info("Waiting for the experiments to be made...")
        get_task_manager().wait()
    experiments = get_experiments('rpl-attacks', silent=True)
    del experiments['BASE']
    for name, params in sorted(experiments.items(), key=lambda x: x[0]):
        sim = params.get('simulation')
        if sim is None:
            continue
        comments = [sim[p] for p in sim.keys() if p.startswith('comment-')]
        report = join(EXPERIMENT_FOLDER, name, 'report.md')
        with open(report) as f:
            content = f.read()
        for comment in comments:
            content = content.replace("Insert your comments here.", comment, 1)
        with open(report, 'w') as f:
            f.write(content)
    logger.debug(" > Running all simulations of 'rpl-attacks.json'...")
    run_all('rpl-attacks')
