# Contributing

Contributions are welcome, especially **new building blocks** for RPL attacks.

## Reporting issues

In case of bug, the framework generates a crash report named `crash-report-[...].txt` in the folder of the experiment it was processing. Please copy its content (without the title) in a [new issue](https://github.com/dhondta/rpl-attacks/issues/new).

For suggestions, please open an issue too and clearly explain, using an example or a use case if appropriate.

## Security

Please do **not** report vulnerabilities in public issues. See the [security policy](https://github.com/dhondta/rpl-attacks/blob/master/SECURITY.md): report them privately through the repository's *Security* tab (*Report a vulnerability*).

Dependencies are audited with [pip-audit](https://github.com/pypa/pip-audit) by the `security` workflow (`.github/workflows/security.yml`), on every push and pull request to `master` and weekly.

## Adding attacks

See [*Building Blocks*](building-blocks.md) for how to make a new attack, then submit it through a Pull Request.

## Testing

The tests need Contiki-NG and its toolchain (see [*Installation*](install.md)):

```shell-session
rpl-attacks$ python3 main.py test
```

or Docker:

```shell-session
rpl-attacks$ docker build -t rpl-attacks . && docker run --rm rpl-attacks test
```

The `build` workflow (`.github/workflows/tests.yml`) does the same with Python 3.10 to 3.13, on every push and pull request to `master`.

## Building this documentation

```shell-session
$ pip install -r docs/requirements.txt
$ mkdocs serve -f docs/mkdocs.yml          # live preview at http://127.0.0.1:8000
$ mkdocs build --strict -f docs/mkdocs.yml
```

Read the Docs builds the site from `.readthedocs.yaml` at the root of the repository.
