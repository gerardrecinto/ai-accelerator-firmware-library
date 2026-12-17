# SPDX-License-Identifier: Apache-2.0
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import affected  # noqa: E402

G = {"comm-fw": [], "control-fw": ["comm-fw"], "driver-if": ["control-fw", "comm-fw"],
     "host-os-layer": ["driver-if"]}


def test_leaf_change_pulls_in_dependents_in_order():
    assert affected.affected(["components/comm-fw/src/ringbuf.c"], G) == \
        ["comm-fw", "control-fw", "driver-if", "host-os-layer"]


def test_top_change_stays_alone():
    assert affected.affected(["components/host-os-layer/src/host.cpp"], G) == ["host-os-layer"]


def test_middle_change():
    assert affected.affected(["components/driver-if/include/accel/driver.h"], G) == ["driver-if", "host-os-layer"]


def test_shared_build_input_selects_everything():
    assert len(affected.affected(["tools/lanes.sh"], G)) == 4


def test_docs_only_selects_nothing():
    assert affected.affected(["README.md", "docs/ARCHITECTURE.md", "modules/01-x/README.md"], G) == []
