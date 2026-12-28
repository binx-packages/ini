# Contributing to ini

Thanks for helping! ini is BinX's package for simple settings files: `.ini`, `.gitconfig`, `.properties`, and those of PHP and Python.

## Reporting a problem or an idea

Questions and open-ended ideas go to the [discussions board](https://github.com/orgs/binx-lang/discussions), shared by every BinX repository. For a bug or a concrete change, use the issue forms: they ask for what's needed to act on it (the file, or the few lines that show it, the dialect, what you expected, `binx --version`). Take passwords and names out of a file first. Search the issues too; it may already be there. A security problem (a crash or a hang on a hostile file, a value that comes from somewhere it shouldn't) goes to GitHub's private [Report a vulnerability](https://github.com/binx-packages/ini/security/advisories/new) form, never a public issue.

## Pull requests

Every change comes with a test, and `./test.sh` passes: it runs the tests and requires every line of the package to run. Format with `binx fmt`, and say what changed in the README.

Two rules come before all others. **A dialect reads a file as its own program does**: when they differ, the program is right, or the README says under Limits why not. And **a change to a file touches nothing else**: what a person wrote stays byte for byte.

- A change to how files are read also runs against more cases than the repository has. Each program in `tools/compare` says at its top how to run it, and which file of `tests/data/` it writes. Change its seed for other cases, run `binx test tests/programs_test.bx --timeout 60000`, and go back to the file that was there.
- The package needs no permission: `binx check --permissions ini.bx` says that nothing reaches the files, the network or the environment.
- A change that touches speed comes with the numbers of `bench/run.sh` before and after.

The files of `tests/data/` are written by the programs in `tools/`. Don't edit them by hand.

For anything bigger than a fix, open an issue first. One pull request per change.

Everything else (how to behave, what makes a good change) is in the [BinX contributing guide](https://github.com/binx-lang/compiler/blob/main/CONTRIBUTING.md).

## License of contributions

This repository is licensed under the [Apache License, Version 2.0](LICENSE). By sending a pull request, you agree that your contribution is licensed the same way (section 5 of the license), including its patent grant. Only send code you wrote yourself, or code whose license allows it.
