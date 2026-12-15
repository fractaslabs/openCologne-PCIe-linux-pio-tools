# SPDX-FileCopyrightText: 2026 Fractas d.o.o. and Milan Jelicanin
# SPDX-License-Identifier: BSD-3-Clause

"""Blink one LED through PCIe BAR0 on Linux."""

import argparse
import mmap
import os
import time
from ctypes import c_uint32
from pathlib import Path

LED = 0x100
DEVICES = Path("/sys/bus/pci/devices")
PCI_IDS = {("0xcc00", "0xcc00"), ("0x1397", "0xcc00"), ("0x1397", "0x4d32")}


def blink(bar, hz, count, verify):
    def write(value):
        # Use a single 32-bit MMIO access and keep no view alive when mmap closes.
        c_uint32.from_buffer(bar, LED).value = value
        if verify:
            actual = c_uint32.from_buffer(bar, LED).value
            if actual & 1 != value:
                raise OSError(f"LED register: wrote {value}, read back {actual:#x}")

    half_period = 0.5 / hz
    cycles = 0
    try:
        while count == 0 or cycles < count:
            for value in (1, 0):
                write(value)
                time.sleep(half_period)
            cycles += 1
    finally:
        write(0)


def find_card(bdf):
    matches = [
        dev for dev in DEVICES.iterdir()
        if (bdf is None or dev.name == bdf)
        and ((dev / "vendor").read_text().strip(), (dev / "device").read_text().strip()) in PCI_IDS
    ]
    if not matches:
        raise OSError("no matching PCIe card found")
    if len(matches) > 1:
        raise OSError("multiple cards found, select one with --bdf")
    return matches[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bdf", help="PCI address, e.g. 0001:01:00.0")
    parser.add_argument("--hz", type=float, default=1, help="cycles per second (default 1)")
    parser.add_argument("--count", type=int, default=0, help="cycles, 0 runs until Ctrl+C")
    parser.add_argument("--verify", action="store_true", help="check bit 0 after each write")
    args = parser.parse_args(argv)
    if not 0.001 <= args.hz <= 1000 or args.count < 0:
        parser.error("use 0.001 to 1000 Hz and a non-negative count")

    dev = find_card(args.bdf)
    if (dev / "driver").exists():
        raise OSError(f"{dev.name} is in use by a driver")
    enable = dev / "enable"
    enable.write_text("1")
    try:
        fd = os.open(dev / "resource0", os.O_RDWR | os.O_SYNC)
        with os.fdopen(fd, "r+b", buffering=0), mmap.mmap(fd, 4096) as bar:
            blink(bar, args.hz, args.count, args.verify)
    finally:
        enable.write_text("0")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
    except (OSError, ValueError) as error:
        raise SystemExit(f"blink.py: {error}")
