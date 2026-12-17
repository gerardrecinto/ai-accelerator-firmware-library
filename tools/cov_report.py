#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuild a function coverage report from the serial log of a firmware run.

The firmware prints lines like  COV:7e c0 ... (hex of one frame). We decode
the frames (CRC checked), map addresses to function names with nm, and report
which functions in components/ ran.

  tools/cov_report.py serial.log build/qemu-cov/hwtest.elf [--json out.json] [--html out.html]
"""
import argparse
import json
import re
import subprocess
import sys

SOF = 0x7E


def crc16(data, crc=0xFFFF):
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def decode_frames(text):
    """Yield (type, payload) for every valid COV: line. Count bad ones."""
    good, bad = [], 0
    for line in text.splitlines():
        m = re.match(r"^COV:([0-9a-fA-F]+)$", line.strip())
        if not m:
            continue
        raw = bytes.fromhex(m.group(1))
        if len(raw) < 5 or raw[0] != SOF or len(raw) != raw[2] + 5:
            bad += 1
            continue
        crc = (raw[-2] << 8) | raw[-1]
        if crc16(raw[1:-2]) != crc:
            bad += 1
            continue
        good.append((raw[1], raw[3:-2]))
    return good, bad


def parse_hits(frames):
    hits, end = {}, None
    for ftype, payload in frames:
        if ftype == 0xC0:
            for i in range(0, len(payload), 6):
                addr = int.from_bytes(payload[i:i + 4], "little")
                hits[addr] = hits.get(addr, 0) + int.from_bytes(payload[i + 4:i + 6], "little")
        elif ftype == 0xC1:
            end = {"used": int.from_bytes(payload[0:2], "little"),
                   "overflow": int.from_bytes(payload[2:4], "little"),
                   "slots": int.from_bytes(payload[4:6], "little")}
    return hits, end


def functions(elf, nm="arm-none-eabi-nm", scope="components/"):
    out = subprocess.run([nm, "-l", "-S", "-n", "--defined-only", elf],
                         capture_output=True, text=True, check=True).stdout
    funcs = []
    for line in out.splitlines():
        parts = line.split("\t")
        head = parts[0].split()
        if len(head) < 4 or head[2] not in ("T", "t"):
            continue
        where = parts[1] if len(parts) > 1 else ""
        if scope not in where:
            continue
        funcs.append({"addr": int(head[0], 16) & ~1, "size": int(head[1], 16),
                      "name": head[3], "file": where.split(":")[0].split(scope, 1)[-1]})
    return funcs


def build_report(funcs, hits):
    rows = []
    for f in funcs:
        rows.append({**f, "hits": hits.get(f["addr"], 0)})
    covered = sum(1 for r in rows if r["hits"])
    files = {}
    for r in rows:
        d = files.setdefault(r["file"], [0, 0])
        d[1] += 1
        d[0] += 1 if r["hits"] else 0
    return {"functions": len(rows), "covered": covered,
            "percent": round(100.0 * covered / len(rows), 1) if rows else 0.0,
            "files": {k: {"covered": v[0], "total": v[1]} for k, v in sorted(files.items())},
            "uncovered": [r["name"] for r in rows if not r["hits"]],
            "rows": rows}


def text(rep, end, bad):
    lines = ["Function coverage from serial export (firmware without a filesystem)",
             "-" * 68, "%-34s %8s %8s" % ("file", "covered", "total")]
    for f, d in rep["files"].items():
        lines.append("%-34s %8d %8d" % (f, d["covered"], d["total"]))
    lines += ["-" * 68, "TOTAL %d/%d functions = %.1f%%" % (rep["covered"], rep["functions"], rep["percent"])]
    if rep["uncovered"]:
        lines.append("never entered: " + ", ".join(rep["uncovered"]))
    if end:
        lines.append("hash table: %d of %d slots used, %d lost" % (end["used"], end["slots"], end["overflow"]))
    if bad:
        lines.append("WARNING: %d frame(s) failed CRC or framing and were dropped" % bad)
    return "\n".join(lines)


def html(rep):
    rows = "".join("<tr class='%s'><td>%s</td><td>%s</td><td>%d</td></tr>" %
                   ("hit" if r["hits"] else "miss", r["file"], r["name"], r["hits"]) for r in rep["rows"])
    return ("<!doctype html><meta charset=utf-8><title>Firmware coverage</title>"
            "<style>body{font:14px system-ui;margin:2rem}td,th{padding:.2rem .8rem;text-align:left}"
            ".miss{background:#fde8e8}.hit{background:#e6f6ea}</style>"
            "<h1>Function coverage: %.1f%% (%d/%d)</h1><table><tr><th>file</th><th>function</th><th>hits</th></tr>%s</table>"
            % (rep["percent"], rep["covered"], rep["functions"], rows))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("elf")
    ap.add_argument("--json")
    ap.add_argument("--html")
    ap.add_argument("--nm", default="arm-none-eabi-nm")
    ap.add_argument("--min", type=float, default=0.0, help="fail below this percent")
    a = ap.parse_args()
    frames, bad = decode_frames(open(a.log).read())
    if not frames:
        print("no coverage frames found in %s" % a.log, file=sys.stderr)
        return 2
    hits, end = parse_hits(frames)
    rep = build_report(functions(a.elf, a.nm), hits)
    print(text(rep, end, bad))
    if a.json:
        json.dump(rep, open(a.json, "w"), indent=1)
    if a.html:
        open(a.html, "w").write(html(rep))
    return 1 if rep["percent"] < a.min or bad else 0


if __name__ == "__main__":
    sys.exit(main())
