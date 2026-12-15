// SPDX-FileCopyrightText: 2026 Fractas d.o.o. and Milan Jelicanin
// SPDX-License-Identifier: BSD-3-Clause

// Replay the same BAR0 writes on both card_io configurations.
module test_blink;
    timeunit 1ns;
    timeprecision 1ps;

    bit clk, rst_n, req, we;
    logic [31:0] samples [0:4];
    logic [31:0] data, readback [0:1];
    logic [7:0] led [0:1];

    always #5 clk = ~clk;

    for (genvar level = 0; level < 2; level++) begin : cards
        card_io #(.LEVEL(level)) dut (
            .clk, .rst_n, .req, .we,
            .addr(10'h040),  // BAR0 byte offset 0x100, address bits [11:2]
            // A read must return the stored word, even when the bus carries its inverse.
            .be(4'hf), .wdata(we ? data : ~data), .rdata(readback[level]),
            .btn_pin(3'b0), .link_up(1'b1), .irq_mode(2'b0), .led(led[level])
        );
    end

    initial begin
        $readmemh("led.hex", samples);
        @(negedge clk);
        rst_n = 1;
        req = 1;
        foreach (samples[i]) begin
            data = samples[i];
            we = 1;
            @(negedge clk);
            we = 0;
            @(negedge clk);
            if ($isunknown(data) || readback[0] !== data || readback[1] !== data)
                $fatal(1, "BAR0 readback mismatch at sample %0d", i);
            if (led[0] !== data[7:0])
                $fatal(1, "PCIe LED0 mismatch at sample %0d", i);
            if (led[1] !== {6'b0, data[0], 1'b1})
                $fatal(1, "M.2 LED1 or link LED mismatch at sample %0d", i);
        end
        $display("HDL: PCIe and M.2 LED outputs passed");
        $finish;
    end
endmodule
