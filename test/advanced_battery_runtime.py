#!/usr/bin/env python3
"""Compile battery.c on the host against controlled AWTK and sysfs doubles.

The MIPS pointer-field accessor alone is adapted to the host ABI. The production
battery, persistence parser, state transitions and widget update code are run.
No extracted firmware is executed and no device paths are accessed.
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def function(src, signature):
    start = src.index(signature)
    opening = src.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        depth += (src[end] == '{') - (src[end] == '}')
        end += 1
    return src[start:end] + '\n'


def main():
    battery = (ROOT / 'patch/battery.c').read_text()
    home = (ROOT / 'patch/home.c').read_text()
    battery = re.sub(r'^#include .*$', '', battery, flags=re.M)
    parent = function(battery, 'static void *bp_parent(')
    battery = battery.replace(parent, 'static void *bp_parent(void *w) { return ((Widget *)w)->parent; }\n')
    fixture = (ROOT / 'test/data/advanced_battery_runtime.c').read_text()
    src = fixture.replace('/* BATTERY_IMPLEMENTATION */', function(home, 'int set_read(') + function(home, 'int home_set_digit(') + battery)
    with tempfile.TemporaryDirectory() as tmp:
        source, exe = Path(tmp) / 'test.c', Path(tmp) / 'test'
        source.write_text(src)
        subprocess.run([os.environ.get('CC', 'cc'), '-std=c99', '-O2', '-I', str(ROOT / 'patch'), str(source), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    main()
