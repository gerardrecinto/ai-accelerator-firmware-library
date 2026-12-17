@echo off
rem SPDX-License-Identifier: Apache-2.0
rem Python-side CI checks on Windows: affected-component logic, SDK tools, aggregator, license tags.
rem The C lanes need the Linux toolchain image, so they stay in tools\lanes.sh.
setlocal
cd /d "%~dp0\.."
python -m pytest -q tests\tools aggregator\tests || exit /b 1
python tools\license_check.py || exit /b 1
echo components/comm-fw/src/ringbuf.c| python tools\affected.py || exit /b 1
echo windows lane ok
