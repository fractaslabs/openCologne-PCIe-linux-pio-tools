# SPDX-FileCopyrightText: 2026 Fractas d.o.o. and Milan Jelicanin
# SPDX-License-Identifier: BSD-3-Clause

import io
import unittest
from contextlib import redirect_stderr
from ctypes import c_uint32
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import blink


class BlinkTests(unittest.TestCase):
    def test_two_cycles_and_a_final_off(self):
        bar = bytearray(4096)
        samples = []

        def sample(delay):
            self.assertLess(len(samples), 4, "too many half-cycles for two blinks")
            samples.append((delay, int.from_bytes(bar[0x100:0x104], "little")))

        with patch("time.sleep", sample):
            blink.blink(bar, hz=5, count=2, verify=True)
        self.assertEqual(samples, [(0.1, 1), (0.1, 0), (0.1, 1), (0.1, 0)])
        self.assertEqual(bar, bytes(4096))

    def test_bad_readback_stops_blinking_and_switches_off(self):
        led = c_uint32(1)
        with patch("blink.c_uint32") as word:
            # The first read reports OFF even though the last write was ON.
            word.from_buffer.side_effect = [led, c_uint32(0), led, led]
            with self.assertRaisesRegex(OSError, "read back"):
                blink.blink(bytearray(4096), hz=5, count=1, verify=True)
        self.assertEqual(led.value, 0)

    def test_final_off_is_verified(self):
        led = c_uint32()
        with patch("time.sleep"), patch("blink.c_uint32") as word:
            # One normal ON/OFF cycle, then the final OFF reads back as ON.
            word.from_buffer.side_effect = [led, led, led, led, led, c_uint32(1)]
            with self.assertRaisesRegex(OSError, "wrote 0, read back 0x1"):
                blink.blink(bytearray(4096), hz=5, count=1, verify=True)


class LinuxTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(blink, "DEVICES", self.root))
        self.dev = self.root / "0001:01:00.0"
        self.dev.mkdir()
        (self.dev / "vendor").write_text("0xcc00")
        (self.dev / "device").write_text("0xcc00")
        (self.dev / "enable").write_text("0")
        self.resource = self.dev / "resource0"
        self.resource.write_bytes(bytes(4096))

    def test_default_runs_at_one_hz_until_ctrl_c(self):
        samples = []

        def sample(delay):
            samples.append((delay, self.resource.read_bytes()[0x100]))
            if len(samples) == 3:
                raise KeyboardInterrupt

        with patch("time.sleep", sample), self.assertRaises(KeyboardInterrupt):
            blink.main([])
        self.assertEqual(samples, [(0.5, 1), (0.5, 0), (0.5, 1)])
        self.assertEqual(self.resource.read_bytes()[0x100], 0)
        self.assertEqual((self.dev / "enable").read_text(), "0")

    def test_invalid_options_fail_before_opening_a_card(self):
        for args in (["--hz", "0"], ["--hz", "nan"], ["--count", "-1"]):
            with self.subTest(args=args), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    blink.main(args)
                self.assertEqual(error.exception.code, 2)

    def test_two_cards_require_an_explicit_address(self):
        other = self.root / "0000:01:00.0"
        other.mkdir()
        (other / "vendor").write_text("0xcc00")
        (other / "device").write_text("0xcc00")
        with self.assertRaisesRegex(OSError, "multiple cards"):
            blink.main(["--count", "1"])
        with patch("time.sleep", side_effect=[None, None]):
            blink.main(["--bdf", self.dev.name, "--count", "1", "--verify"])
        self.assertFalse((other / "enable").exists())

    def test_refuse_an_unknown_or_driver_bound_device(self):
        (self.dev / "device").write_text("0xffff")
        with self.assertRaisesRegex(OSError, "no matching"):
            blink.main(["--count", "1"])
        (self.dev / "device").write_text("0xcc00")
        (self.dev / "driver").mkdir()
        with self.assertRaisesRegex(OSError, "driver"):
            blink.main(["--count", "1"])
