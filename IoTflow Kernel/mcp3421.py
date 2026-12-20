# SPDX-License-Identifier: MIT
"""MCP3421 one-shot I2C conversions (Microchip DS22003E, sections 5.2–5.3)."""


class MCP3421:
    ADDRESS = 0x68
    # Integer SPS -> (resolution, S1:S0, nominal ms, worst-case ms).
    # Ceil(1000 / minimum SPS): 176, 44, 11 and 2.75 SPS respectively.
    RATES = {
        240: (12, 0, 5, 6),
        60: (14, 1, 17, 23),
        15: (16, 2, 67, 91),
        4: (18, 3, 267, 364),  # 3.75 SPS nominal
    }
    # Allow five 10 ms main-loop ticks for scheduling and bus traffic.
    POLL_MARGIN_MS = 50

    def __init__(self, i2c, addr=ADDRESS, sampling_rate=4):
        if addr != self.ADDRESS or sampling_rate not in self.RATES:
            raise ValueError("Invalid Combo2 ADC address or sampling rate")
        self.i2c = i2c
        self.addr = addr
        self.bits, self.rate_index, self.first_poll_ms, worst_ms = self.RATES[sampling_rate]
        self.timeout_ms = worst_ms + self.POLL_MARGIN_MS
        self.frame_size = 4 if self.bits == 18 else 3

    def start(self, pga):
        if pga not in (1, 8):
            raise ValueError("Invalid Combo2 PGA")
        self.last_frame = None
        self.pga = pga
        self.settings = (self.rate_index << 2) | (3 if pga == 8 else 0)
        # RDY=1 starts a new conversion, O/C=0 selects one-shot mode.
        count = self.i2c.writeto(self.addr, bytes([0x80 | self.settings]))
        if count is not None and count != 1:
            raise OSError("MCP3421 command not acknowledged")

    def read_ready(self):
        """Return a signed code, or None while the conversion is in progress."""
        frame = self.i2c.readfrom(self.addr, self.frame_size)
        if len(frame) != self.frame_size or (frame[-1] & 0x1F) != self.settings:
            raise OSError("Invalid MCP3421 conversion frame")
        if frame[-1] & 0x80:
            return None
        # A second read would change RDY. Keep the actual frame for bench diagnostics.
        self.last_frame = frame
        # Data is right-aligned. Drop 4/2/0/6 repeated sign bits, then
        # sign-extend D11/D13/D15/D17, never the trailing status byte.
        width = 1 << self.bits
        code = int.from_bytes(frame[:-1], "big") & (width - 1)
        return code - width if code & (width >> 1) else code

    def raw_to_v(self, code):
        return code * 4.096 / ((1 << self.bits) * self.pga)
