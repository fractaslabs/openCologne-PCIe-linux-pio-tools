<!--
SPDX-FileCopyrightText: 2026 Fractas d.o.o. and Milan Jelicanin
SPDX-License-Identifier: BSD-3-Clause
-->

# openCologne-PCIe-linux-pio-tools

`blink.py` uses programmed I/O (PIO) to blink an LED on an openCologne
GateMate FPGA board from a Linux PC.

**Project name:** [openCologne/PCIe](https://nlnet.nl/project/OpenCologne-PCIe/)

**Task:** 6. EP demo / example for PIO access

**Milestones:**

- b. PC Linux-based Test App

- c. Raspberry Pi-based Test App

[openCologne-PCIE](https://github.com/chili-chips/openCologne-PCIE) · [BSD-3-Clause](LICENSE) · [GenAI](https://github.com/chili-chips/openCologne-PCIE/blob/main/CONTRIBUTING.md#genai)

## Blink on a Linux PC

Copy `blink.py` to the Linux PC. It needs only Python 3 and the standard library.

Before running it, check the board and the loaded bitstream.

- Run `lspci -Dnnk`. The script accepts `cc00:cc00`, `1397:cc00` and
  `1397:4d32`. No kernel driver should be bound to the device.
- Linux must be able to map the first 4 KiB of BAR0 through `resource0`.
- Check the bitstream's register map. Bit 0 at BAR0 offset `0x100` must
  turn the LED on when set and off when cleared. The script writes zero
  to the other 31 bits. For `--verify`, bit 0 must read back as written.

If one card matches, run the following command.

```sh
sudo python3 blink.py
```

The LED should blink about once a second. Press Ctrl+C to stop.
The script tries to turn the LED off before it exits.

### Five-cycle bench check

Replace `0001:01:00.0` with the address from `lspci -Dnnk`.
Use `--bdf` whenever more than one card matches.

```sh
sudo python3 blink.py --bdf 0001:01:00.0 --hz 1 --count 5 --verify
echo $?
```

Watch for five flashes in about five seconds. The LED should then stay off.
The script prints nothing on success and `echo $?` should print `0`.
Check the LED by eye even if the register reads back correctly.
Record the board, bitstream and PCI address with the result.

| Option | Meaning |
| --- | --- |
| `--bdf` | Select a PCI device by domain, bus, device and function. |
| `--hz` | Cycles per second, from 0.001 to 1000. The default is 1. |
| `--count` | Number of cycles. The default, 0, runs until interrupted. |
| `--verify` | Read bit 0 after every write, including the final OFF. |

The script exits with `1` if it can't select or access the card, or if
readback fails. This includes a `--bdf` that matches no supported device.
Argument parsing errors, an out-of-range frequency or a negative count
return `2`. Ctrl+C normally returns `130`.

## Unit tests

Run the tests from this directory with Python 3.11 or newer. They require
no board, root privileges or QEMU.

```sh
python3 -B -m unittest discover -s tests/python -v
```

[`tests/python/test_blink.py`](tests/python/test_blink.py) checks the write
sequence, half-period delays, failed readback on the first ON and final OFF,
interruption and device selection. A temporary directory stands in for Linux sysfs.

All seven unit tests passed on macOS (Python 3.11, 3.12 and 3.15) and Linux
(Python 3.13 in Docker). Running Blink on a physical PCIe card requires Linux.

## C and SystemVerilog checks

From the project directory, run the C check with Python and a C11 compiler.

```sh
sh tests/check_blink.sh
```

The script runs two cycles of `blink.py` against a 4 KiB buffer.
[`test_blink.c`](tests/c/test_blink.c) checks the entire buffer at each
half-cycle and after the final OFF. Only the LED word at `0x100` may change.

To run both checks, install Icarus Verilog and pass the path to the
[simulator checkout](https://github.com/intergalaktik/qemu-PCIe-AI/commit/1b1553dc3f0421f4cabdef7542ec64301c24e2d1).

```sh
sh tests/check_blink.sh /path/to/qemu-PCIe-AI
```

[`test_blink.sv`](tests/hdl/test_blink.sv) replays the checked values through
the simulator's `card_io.sv` and checks register readback and LED outputs
for both profiles. This test runs without QEMU or physical hardware.

## QEMU

On a Linux host, follow the [simulator setup instructions](https://github.com/intergalaktik/qemu-PCIe-AI/blob/1b1553dc3f0421f4cabdef7542ec64301c24e2d1/docs/01-install-linux.md).
Set `SIM` to your simulator checkout and run these commands from this directory.
Run `make deps` once per fresh simulator checkout.

```sh
SIM=/path/to/qemu-PCIe-AI
make -C "$SIM" deps
make -C "$SIM" blink PROFILE=pcie SCRIPT="$PWD/blink.py"
make -C "$SIM" blink PROFILE=m2 SCRIPT="$PWD/blink.py"
```

[`blink.yml`](.github/workflows/blink.yml) runs the Python, C and SystemVerilog
checks and both QEMU profiles on pushes to `ci-testing` and pull requests
targeting that branch. It pins the
[simulator revision](https://github.com/intergalaktik/qemu-PCIe-AI/commit/1b1553dc3f0421f4cabdef7542ec64301c24e2d1).
`SCRIPT` selects this project's standalone script. Without it, the simulator
would test its own example.

The guest runs five cycles at 5 Hz with verification. The trace must show
11 writes and 11 reads, including the final OFF, and the expected LED outputs.

| Profile | Expected output |
| --- | --- |
| `pcie` | LED0 blinks and finishes off. |
| `m2` | LED1 blinks and finishes off. LED0 stays on to indicate link status. |

## Development

OpenAI Codex (GPT-6) helped review the code and generated parts of tests, the GitHub Actions workflow and this documentation. GPT-6.3 Astra also reviewed the code.

## Acknowledgements

[![NLnet](https://nlnet.nl/logo/banner-320x120.png)](https://nlnet.nl/project/OpenCologne-PCIe/)

This project was funded through the NGI0 Commons Fund, a fund established by NLnet with financial support from the European Commission's Next Generation Internet programme, under the aegis of DG Communications Networks, Content and Technology under grant agreement No 101135429. Additional funding is made available by the Swiss State Secretariat for Education, Research and Innovation (SERI).
