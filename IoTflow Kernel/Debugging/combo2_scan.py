# SPDX-License-Identifier: MIT
"""Combo2 rev 3.11 voltage test on IoTsmart ESP32-S3 v1.02 (MicroPython).

Run standalone with the updated Kernel modules in lib/, not alongside main.py.
Power off before wiring. Open SB7–SB10 for voltage mode. Apply distinct known
voltages to AIN0..3 (+ relative to -), e.g. 1, 2, 3, 4 V. Disconnect loads.
Power-cycle both boards. This test never configures the TCA or drives RL/DO.
For a meter check, set HOLD_INPUT to 0..3 and probe U2 A1:A0 (pins 9:10).
Ctrl-C releases AP2/AP3. A TCA input read verifies AP levels, not ADR levels
after the transistor stages or the actual analog signal path.
"""

import time
from binascii import hexlify
from machine import I2C, Pin
from analog_driver import AnalogDriver
from mcp3421 import MCP3421

HOLD_INPUT = 1  # None: scan all four; 0..3: hold one mux selection
TCA_ADDRESS = 0x27  # Auto-detect one TCA9534/A candidate, or set the strapped address
SDA, SCL = 16, 15
AP2, AP3 = 10, 11
GAIN = 0.2048


def check_bus(bus):
    devices = bus.scan()
    print("I2C0 SDA=16 SCL=15:", [hex(addr) for addr in devices])
    if MCP3421.ADDRESS not in devices:
        raise OSError("No ACK at MCP3421 address 0x68; check power, SDA/SCL and ADC variant")
    candidates = [addr for addr in devices if 0x20 <= addr <= 0x27 or 0x38 <= addr <= 0x3F]
    addr = TCA_ADDRESS
    if addr is None and len(candidates) == 1:
        addr = candidates[0]
    if addr not in candidates:
        raise OSError("Cannot identify one expander; check straps and set TCA_ADDRESS")

    # P2/P3 are wired directly to the MCU selectors. Check before Pin.OUT.
    direction = bus.readfrom_mem(addr, 0x03, 1)[0]
    print("TCA candidate {} configuration: 0x{:02X}".format(hex(addr), direction))
    if (direction & 0x0C) != 0x0C:
        raise OSError("TCA P2/P3 not both Hi-Z; stop other firmware and power-cycle the board")
    polarity = bus.readfrom_mem(addr, 0x02, 1)[0]
    return addr, polarity


def main(hold=HOLD_INPUT, passes=None):
    if hold is not None and hold not in range(4):
        raise ValueError("HOLD_INPUT must be None or 0..3")
    channels = range(4) if hold is None else (hold,)
    bus = I2C(0, sda=Pin(SDA), scl=Pin(SCL), freq=400000)
    addr, polarity = check_bus(bus)

    def report(channel, frame, code, adc_v, elapsed):
        inputs = bus.readfrom_mem(addr, 0x00, 1)[0] ^ polarity
        selected = (inputs >> 2) & 3
        if selected != channel:
            raise OSError("Mux mismatch: requested AIN{}, TCA P3:P2={:02b}".format(channel, selected))
        print("AIN{} AP3:AP2={:02b} data={} status=0x{:02X} code={} "
              "ADC={:.6f} V input(unclamped)={:.5f} V ready at {} ms".format(
                  channel, selected, hexlify(frame[:-1]).decode(), frame[-1], code,
                  adc_v, adc_v / GAIN, elapsed))

    print("MCP3421 0x68: 18-bit x1, command 0x8C, settle 30 ms; AP2=10 AP3=11")
    if hold is not None:
        print("Holding AIN{}; expected ADR1:ADR0={:02b}".format(hold, hold))
    try:
        driver = AnalogDriver(bus, {
            "mezzanine_type": "IoTextra Combo2",
            "hardware": {
                "adc_type": 3, "adc_i2c_addrs": ["0x68"], "adc_sampling_rate": 4,
                "gpio_host_pins": {3: AP2, 4: AP3}, "mux_settle_ms": 30,
            },
            "channels": [
                {"channel_type": "2", "channel_number": i, "measurement_range": "0b00000011",
                 "adc_hardware_gain": GAIN} for i in channels
            ],
        })
        count = 0
        start = time.ticks_ms()
        while passes is None or count < passes:
            values = driver.read_all_analog_channels(trace=report)
            if values is not None:
                count += 1
                duration = time.ticks_diff(time.ticks_ms(), start)
                failed = [i for i in channels if values[i] is None]
                print("Scan {} ({} ms), clamped V: {}".format(count, duration, values))
                if failed:
                    print("FAILED inputs:", failed)
                start = time.ticks_ms()
            time.sleep_ms(10)
    finally:
        Pin(AP2, Pin.IN)
        Pin(AP3, Pin.IN)


if __name__ == "__main__":
    try:
        main()
    except OSError as exc:
        print("Combo2 test stopped:", exc)
