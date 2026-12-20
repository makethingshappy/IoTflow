# IoTextra Combo2 rev 3.11 in IoTflow

**Hardware validation is incomplete.** The tested board communicated over I²C
but did not reproduce the applied voltages. Check the power issue below before
applying analog signals or connecting loads.

## Bench observations and suspected U4 pinout mismatch

On one Combo2 with an IoTsmart ESP32-S3 v1.02, the MCP3421 responded at `0x68`
and the TCA9534 at `0x27` with direction register `0x0F`. The expander read back
all four AP3:AP2 combinations. ADC status `0x0C` and observed readiness at
272–273 ms were consistent with 18-bit one-shot operation. These checks verify
neither the address levels at U2 after the transistor stages nor analog routing.

With AIN1 stepped from 0 to 3 to 6 V, all four inputs stayed near zero (raw
codes 21–32). The reported C12 reading was 2.67 V (nominal 2.7 V), TP2 appeared
near 0 V, and C9 measured **4.7 V instead of the nominal 12 V**. The
[TMUX4052 datasheet, §6.4](https://www.ti.com/lit/ds/symlink/tmux4052.pdf)
specifies a minimum 5 V single supply and limits analog signals to the supply rails.

Sheet 1 of `IoTextra_Combo2_3-11_OUTPUT.pdf` assigns U4 pin 1 to VIN and pin 5
to SW. The [TI LMR62014 datasheet, p. 2](https://www.ti.com/lit/ds/symlink/lmr62014.pdf)
specifies **pin 1 = SW, pin 5 = VIN**. The drawing ties pin 4 (enable) to the
5 V supply, not an MCU GPIO. A 4.7 V reading is consistent with input voltage
passing through L2 and D13 without boosting, but does not establish the cause.

Keep the affected board unpowered until the fitted U4, its orientation and
actual PCB routing have been checked against the manufacturer's pinout. The
schematic discrepancy is not proof of a fault on every assembly. Do not work
around the undervoltage by changing ADC gain or applying a higher input voltage.

## Configuration and runtime

- Install the updated Kernel, including [mcp3421.py](../IoTflow%20Kernel/mcp3421.py),
  before uploading [Combo2.json](../IoTflow%20Forge/Combo2.json) through Forge.
  Set the bootstrap I²C pins in `config.py` **before** reading EEPROM. The
  [v1.02 host map](https://github.com/makethingshappy/IoTsmart/blob/main/ESP32-S3/v.1.02/host-map.yaml)
  uses bus 0, SDA 16, SCL 15 and AP0–AP7 on GPIOs 8, 9, 10, 11, 4, 5, 6, 7.
  Check the expander address against the fitted variant and straps.
- Forge uses interface `22` for AIN0–3, rejects bipolar ranges, and checks
  the eight channel roles, pin conflicts, ADC settings and EEPROM readback.
  The four active-low outputs are RL1, RL2, DO1 and DO2 on MQTT channels 5–8.
  I²C mode uses P4–P7 with direction mask `0x0F`; direct GPIO mode uses AP4–AP7.
  The ADC requires I²C in both modes. `IotDriver` is unchanged.
- `AnalogDriver` drives AP2/A0 and AP3/A1 directly, waits `mux_settle_ms`
  (default 30), then starts a single conversion. It holds the selection until
  completion or failure. Integer SPS 240/60/15/4 select 12/14/16/18 bits.
  The default 4 represents 3.75 SPS; the timeout allows 364 ms for conversion
  at the slowest specified rate plus 50 ms for scheduling.
- The driver sign-extends the selected data width, uses PGA ×8 for 0–0.5 V
  and ×1 otherwise, then applies gain correction (`0.2048`), shunt scaling
  where applicable (249 Ω = 0.249 kΩ for mA), offset and range limits.
  Each completed sweep publishes valid readings on `/analog/0` through
  `/analog/3` under the base topic, including unchanged values. Failed samples
  are omitted, not replaced by old readings.
- The serializer appends an optional `AD` extension after the full-byte `GP`
  GPIO map. The legacy layout and reserved relay-state page are unchanged.
  Without the extension, Analog, Analog 2 and Combo use ADS1115 (2), Analog3
  uses its existing ADS7828 (5), and Combo2 uses MCP3421 (3). Only Combo2
  interprets calibration offsets as signed milliscale values.
- Startup and live configuration use the same runtime settings builder.
  A live update releases old mux pins and recreates the drivers. Across boards,
  ordinary digital polling now requires both a configured type-1 channel and
  an input bit in `pin_config`. Sampled ISO1211 inputs keep their own polling path.

## Verification

Run `python3 -B "IoTflow Kernel/Debugging/test_combo2.py" -v` from the repository
root. These are simulated tests, including the 5.000 V and 20.0 mA reference
codes, timing, error recovery, output routing, EEPROM compatibility and Forge.

Only after hardware clearance, use [combo2_scan.py](../IoTflow%20Kernel/Debugging/combo2_scan.py)
standalone. It currently holds AIN1 (`HOLD_INPUT = 1`); set it to `None` for
four-channel scanning. Verify the mux address at U2, TP2 voltage, channel
order, relay/DO operation in both modes and persistence after power cycling
on hardware. With SB8 open and 3 V across AIN1, expect about 0.6144 V at TP2.
