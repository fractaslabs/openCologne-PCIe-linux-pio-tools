#!/bin/sh
# SPDX-FileCopyrightText: 2026 Fractas d.o.o. and Milan Jelicanin
# SPDX-License-Identifier: BSD-3-Clause
set -eu

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# Capture two cycles from the real script without waiting or touching a card.
python3 -B - > "$tmp/bar.bin" <<'PY'
import sys
from unittest.mock import patch
import blink

bar = bytearray(4096)
# A partial write must leave a visible byte, even on the first ON and final OFF.
led = memoryview(bar)[0x100:0x104]
led[:] = b"\xff" * 4
samples = 0

def sample(delay):
    global samples
    if samples >= 4:
        raise SystemExit("too many half-cycles for two blinks")
    samples += 1
    sys.stdout.buffer.write(bar)
    led[:] = b"\xff" * 4

with patch("time.sleep", sample):
    blink.blink(bar, hz=5, count=2, verify=True)
sys.stdout.buffer.write(bar)
PY

cc -std=c11 -Wall -Wextra -Werror tests/c/test_blink.c -o "$tmp/check"
"$tmp/check" < "$tmp/bar.bin" > "$tmp/led.hex"
echo "C: BAR0 snapshots passed"

if [ "$#" -gt 0 ]; then
    iverilog -g2012 -s test_blink -o "$tmp/test" \
        "$1/rtl/card_io/card_io.sv" tests/hdl/test_blink.sv
    cd "$tmp"
    vvp ./test
fi
