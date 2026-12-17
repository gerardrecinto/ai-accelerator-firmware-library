# Contributing

Small patches are best. Before you open one:

```
docker build -t aiafl:dev .
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/work aiafl:dev tools/lanes.sh all
```
If it is red, say which lane in the pull request.

- Changing a public header under `components/*/include`: run `python3 tools/sdk.py api-record <component>` and bump `VERSION` and `abi` when the change breaks callers.
- New source file: add `SPDX-License-Identifier: Apache-2.0` (`python3 tools/license_check.py --add`).
- New module or exercise: the reference solution must pass and the exercise must fail (`tools/check_modules.sh`).
- Keep claims checkable. If you add a number to a doc, say which command prints it.
- Commit messages: one line, what changed, plain words.

Ideas that would help: a Klocwork or Parasoft report importer for the dashboard, a RISC-V QEMU target, a custom QEMU device for the engine, x86_64 CI results, a Gerrit trigger example.
