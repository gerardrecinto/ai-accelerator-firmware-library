# SPDX-License-Identifier: Apache-2.0
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import qemu_run  # noqa: E402


def elf(path, cpu):
    """The first 20 bytes of an ELF file: magic, then the CPU at offset 18."""
    path.write_bytes(b"\x7fELF" + bytes(14) + cpu.to_bytes(2, "little"))
    return str(path)


@pytest.mark.parametrize("cpu,qemu,board", [
    (40, "qemu-system-arm", "mps2-an385"),
    (243, "qemu-system-riscv32", "virt"),
])
def test_board_comes_from_the_elf(tmp_path, cpu, qemu, board):
    program, args = qemu_run.machine(elf(tmp_path / "fw.elf", cpu))
    assert program == qemu and args[:2] == ["-M", board]


def test_other_files_give_a_plain_error(tmp_path, capsys, monkeypatch):
    script = tmp_path / "notes.txt"
    script.write_text("hello")
    for path, words in [(str(script), "is not an ELF file"),
                        (elf(tmp_path / "x86.elf", 62), "built for CPU 62"),
                        (str(tmp_path / "missing.elf"), "missing.elf")]:
        monkeypatch.setattr(sys, "argv", ["qemu_run.py", path])
        assert qemu_run.main() == 2
        assert words in capsys.readouterr().err
