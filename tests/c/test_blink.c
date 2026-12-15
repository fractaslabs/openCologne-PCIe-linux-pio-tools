// SPDX-FileCopyrightText: 2026 Fractas d.o.o. and Milan Jelicanin
// SPDX-License-Identifier: BSD-3-Clause

// Check each BAR0 snapshot from blink.py, then pass the LED word to the RTL test.
#include <stdio.h>
#include <string.h>

int main(void)
{
    unsigned char bar[4096], expected[4096] = {0};
    const unsigned char states[] = {1, 0, 1, 0, 0};

    for (size_t i = 0; i < sizeof states; ++i) {
        if (fread(bar, 1, sizeof bar, stdin) != sizeof bar) {
            fprintf(stderr, "Missing or incomplete BAR0 sample %zu\n", i);
            return 1;
        }
        expected[0x100] = states[i];
        if (memcmp(bar, expected, sizeof bar) != 0) {
            fprintf(stderr, "Unexpected BAR0 contents at sample %zu\n", i);
            return 1;
        }
        printf("%02x\n", bar[0x100]);
    }
    if (getchar() != EOF || ferror(stdin)) {
        fputs("Unexpected data or read error after final OFF\n", stderr);
        return 1;
    }
    return 0;
}
