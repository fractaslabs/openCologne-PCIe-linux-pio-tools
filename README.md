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

## Development

OpenAI Codex (GPT-6) helped review the code and this documentation. GPT-6.3 Astra also reviewed the code.

## Acknowledgements

[![NLnet](https://nlnet.nl/logo/banner-320x120.png)](https://nlnet.nl/project/OpenCologne-PCIe/)

This project was funded through the NGI0 Commons Fund, a fund established by NLnet with financial support from the European Commission's Next Generation Internet programme, under the aegis of DG Communications Networks, Content and Technology under grant agreement No 101135429. Additional funding is made available by the Swiss State Secretariat for Education, Research and Innovation (SERI).
