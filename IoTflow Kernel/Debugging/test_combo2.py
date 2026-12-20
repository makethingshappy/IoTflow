# SPDX-License-Identifier: MIT
"""Host-only: python3 -B "IoTflow Kernel/Debugging/test_combo2.py" -v

Uses the real Kernel, serializer, IotDriver and Forge with simulated peripherals.
No serial port, network or EEPROM access.
"""

import importlib.util
import io
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


KERNEL = Path(__file__).resolve().parents[1]
FORGE = KERNEL.parent / "IoTflow Forge"


def template(name="Combo2"):
    return json.loads((FORGE / (name + ".json")).read_text())


class Clock:
    now = 0

    @classmethod
    def ticks_ms(cls):
        return cls.now % 65536

    @staticmethod
    def ticks_diff(a, b):
        return (a - b + 32768) % 65536 - 32768

    @classmethod
    def sleep_ms(cls, ms):
        cls.now += ms


class Pin:
    IN, OUT, PULL_UP = 0, 1, 2
    levels = {}
    modes = {}

    def __init__(self, number, mode=None, pull=None):
        self.number = number
        self.modes[number] = mode

    def value(self, level=None):
        if level is not None:
            self.levels[self.number] = level
        return self.levels[self.number]


class Bus:
    def __init__(self):
        self.writes = []
        self.starts = []
        self.reads = []
        self.codes = [16384, 32768, 49152, 65536]
        self.busy_ms = 0
        self.fault = None

    @staticmethod
    def mux():
        # Independent v1.02 wiring, not derived from the configuration under test.
        return (Pin.levels[11] << 1) | Pin.levels[10]

    def writeto(self, addr, data):
        self.writes.append((addr, data))
        if addr == 0x68:
            self.starts.append((Clock.now, self.mux(), data[0]))
            if self.fault == "write":
                raise OSError("NACK")
        return len(data)

    def readfrom(self, addr, size):
        start, channel, command = self.starts[-1]
        assert addr == 0x68 and channel == self.mux()
        assert size == (4 if command & 12 == 12 else 3)
        self.reads.append((Clock.now, channel))
        if self.fault == "read":
            raise OSError("NACK")
        if self.fault == "short":
            return b"\x00"
        status = command & 0x7F
        if self.fault == "wrong":
            status ^= 1
        if Clock.now - start < self.busy_ms:
            status |= 0x80
        return self.codes[channel].to_bytes(size - 1, "big", signed=True) + bytes([status])


class BenchBus(Bus):
    devices = (0x3F, 0x57, 0x68)
    direction = 0xFF
    polarity = 0
    stuck = False

    def scan(self):
        return self.devices

    def readfrom_mem(self, addr, register, size):
        assert addr == 0x3F and size == 1
        if register == 3:
            assert 10 not in Pin.modes and 11 not in Pin.modes
            return bytes([self.direction])
        if register == 2:
            return bytes([self.polarity])
        assert register == 0
        return bytes([((0 if self.stuck else self.mux()) << 2) ^ self.polarity])


with patch.dict(sys.modules, {
    "machine": SimpleNamespace(Pin=Pin, I2C=Mock()),
    "utime": Clock, "ujson": json, "uselect": Mock(), "serial": Mock(),
    "mqtt_manager": SimpleNamespace(MqttManager=Mock()),
}), patch.object(os, "dupterm", create=True), patch("builtins.const", lambda x: x, create=True), \
        patch.object(sys, "path", [str(KERNEL), str(KERNEL / "Debugging")] + sys.path):
    import main
    import analog_driver
    import combo2_scan
    from analog_driver import AnalogDriver
    from config_serializer import pack_config, unpack_config
    import mcp3421
    from mcp3421 import MCP3421
    spec = importlib.util.spec_from_file_location("forge", FORGE / "IoTflow Forge.py")
    forge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(forge)


class Combo2Tests(unittest.TestCase):
    def setUp(self):
        self.enter_patch(patch("sys.stdout", new=io.StringIO()))
        self.enter_patch(patch.object(analog_driver, "time", Clock))
        self.enter_patch(patch.object(combo2_scan, "time", Clock))
        self.enter_patch(patch.object(combo2_scan, "TCA_ADDRESS", None))
        self.enter_patch(patch.dict(sys.modules, mcp3421=mcp3421))
        self.enter_patch(patch.dict(main.config_dict))
        self.enter_patch(patch.object(main, "last_input_state", None))
        Clock.now = 65520  # first settling phase crosses ticks_ms wrap
        Pin.levels.clear()
        Pin.modes.clear()
        self.cfg = template()
        self.expander_address = int(self.cfg["hardware"]["i2c_device_addr"], 16)
        self.bus = Bus()
        main.machine.I2C.return_value = self.bus
        main.MqttManager.is_wifi_connected.return_value = False
        main.MqttManager.return_value = Mock()
        main.driver = main.mqtt = main.analog_driver = main.iso1211_driver = None

    def enter_patch(self, context):
        context.start()
        self.addCleanup(context.stop)

    def step(self, driver, ms=0):
        Clock.now += ms
        return driver.read_all_analog_channels()

    def sweep(self, driver):
        for _ in range(4):
            self.assertIsNone(self.step(driver))
            self.assertIsNone(self.step(driver, 30))
            results = self.step(driver, 267)
        return results

    def test_frames_rates_pga_and_sign(self):
        for sps, bits, cmd, worst in [(240, 12, 0x80, 6), (60, 14, 0x84, 23),
                                      (15, 16, 0x88, 91), (4, 18, 0x8C, 364)]:
            bus = Mock()
            bus.writeto.return_value = 1
            adc = MCP3421(bus, sampling_rate=sps)
            self.assertEqual(adc.timeout_ms, worst + 50)
            for gain in (1, 8):
                adc.start(gain)
                command = cmd | (3 if gain == 8 else 0)
                bus.writeto.assert_called_with(0x68, bytes([command]))
                n = 3 if bits == 18 else 2
                for code in (-(1 << (bits - 1)), -1, 0, 1, (1 << (bits - 1)) - 1):
                    for data in (code.to_bytes(n, "big", signed=True),
                                 (code & ((1 << bits) - 1)).to_bytes(n, "big")):
                        bus.readfrom.return_value = data + bytes([command & 0x7F])
                        self.assertEqual(adc.read_ready(), code)
                        bus.readfrom.assert_called_with(0x68, n + 1)
                    self.assertAlmostEqual(adc.raw_to_v(code), code * 4.096 / (2**bits * gain))

    def test_acceptance_all_ranges_and_clamping(self):
        self.bus.codes = [65536, 65274, 32768, -1]
        for ch, code in zip(self.cfg["channels"], (3, 35, 1, 34)):
            ch["measurement_range"] = bin(code)
        driver = AnalogDriver(self.bus, self.cfg)
        values = self.sweep(driver)
        self.assertAlmostEqual(values[0], 5.0)
        self.assertAlmostEqual(values[1], 20.0, places=3)
        self.assertAlmostEqual(values[2], 0.3125)
        self.assertEqual(values[3], 4)
        self.assertEqual([cmd for _, _, cmd in self.bus.starts], [0x8C, 0x8C, 0x8F, 0x8C])
        for ch, code, offset in zip(self.cfg["channels"], (2, 33, 1, 34), (-0.25, 1, 1, 5)):
            ch.update(measurement_range=bin(code), adc_offset=offset)
        values = self.sweep(AnalogDriver(self.bus, self.cfg))
        self.assertEqual(values[0], 4.75)
        self.assertEqual(values[1], 20)
        self.assertEqual(values[2], 0.5)
        self.assertLess(values[3], 5)  # signed negative code, offset before clamp
        self.assertGreater(values[3], 4)

    def test_settle_slow_ready_and_publication(self):
        self.cfg["channels"].reverse()
        self.cfg["hardware"].pop("mux_settle_ms")
        self.cfg["hardware"].pop("adc_sampling_rate")
        self.bus.busy_ms = 364
        main.update_config(self.cfg)
        self.assertIsNotNone(main.analog_driver)
        for i in range(8):
            for delta in (0, 29, 1, 266, 1, 96, 1):
                Clock.now += delta
                main.check_and_publish_analog()
                if delta == 29:
                    self.assertEqual(len(self.bus.starts), i)
                if delta == 266:
                    self.assertEqual(len(self.bus.reads), 3 * i)
            self.assertEqual(self.bus.starts[i], (Clock.now - 364, i % 4, 0x8C))
        published = main.mqtt.publish.call_args_list
        self.assertEqual(len(published), 8)
        for i, call in enumerate(published):
            self.assertEqual(call.args, (f"iotextra/device_1/analog/{i % 4}", f"{(i % 4 + 1)*1.25:.3f}"))
            self.assertTrue(call.kwargs["retain"])

    def test_bench_script_on_v102_wiring(self):
        bus = BenchBus()
        main.machine.I2C.return_value = bus
        bus.polarity = 0x0C
        combo2_scan.main(hold=None, passes=1)
        self.assertEqual([channel for _, channel, _ in bus.starts], [0, 1, 2, 3])
        self.assertEqual(bus.writes, [(0x68, b"\x8c")] * 4)
        self.assertEqual(Pin.modes, {16: None, 15: None, 10: Pin.IN, 11: Pin.IN})
        log = sys.stdout.getvalue()
        self.assertIn("data=010000 status=0x0C code=65536", log)
        self.assertIn("input(unclamped)=5.00000 V", log)
        self.assertIn("Scan 1", log)

    def test_bench_holds_one_input_and_releases_on_mismatch(self):
        bus = BenchBus()
        bus.direction = 0x0F
        main.machine.I2C.return_value = bus
        combo2_scan.main(hold=2, passes=2)
        self.assertEqual([channel for _, channel, _ in bus.starts], [2, 2])
        Pin.modes.clear()
        bus.stuck = True
        with self.assertRaisesRegex(OSError, "Mux mismatch"):
            combo2_scan.main(hold=2, passes=1)
        self.assertEqual((Pin.modes[10], Pin.modes[11]), (Pin.IN, Pin.IN))

    def test_bench_fails_before_mux_drive(self):
        for devices, direction in (((0x3F,), 0xFF), ((0x68,), 0xFF),
                                   ((0x68, 0x3F, 0x27), 0xFF),
                                   ((0x68, 0x3F), 0xFB), ((0x68, 0x3F), 0xF7)):
            bus = BenchBus()
            bus.devices, bus.direction = devices, direction
            main.machine.I2C.return_value = bus
            with self.assertRaises(OSError):
                combo2_scan.main(passes=1)
            self.assertFalse(bus.writes)
            self.assertEqual(Pin.modes, {16: None, 15: None})

    def test_failed_shots_never_reuse_previous_channel(self):
        for failure in ("write", "read", "short", "wrong", "timeout"):
            driver = AnalogDriver(self.bus, self.cfg)
            for channel in range(4):
                self.bus.fault = failure if channel == 1 else None
                self.step(driver)
                result = self.step(driver, 30)
                if self.bus.fault != "write":
                    result = self.step(driver, 415 if self.bus.fault == "timeout" else 267)
            self.assertEqual(result, {0: 1.25, 1: None, 2: 3.75, 3: 5.0})
            self.assertEqual(self.sweep(driver)[1], 2.5)

    def test_boot_and_live_reconfiguration(self):
        self.cfg["hardware"].update(adc_sampling_rate=60, mux_settle_ms=7)
        restored = unpack_config(pack_config(self.cfg))
        # Stop after startup, before the first iteration of the serial/MQTT loop.
        with patch.object(main, "EEPROM"), patch.object(main, "read_eeprom_config", return_value=restored), \
                patch.object(main.time, "sleep"), patch.object(main.uselect, "poll", side_effect=KeyboardInterrupt), \
                patch.object(main, "AnalogDriver", wraps=AnalogDriver) as create_adc:
            with self.assertRaises(KeyboardInterrupt):
                main.main()
            create_adc.assert_called_once()
        driver = main.analog_driver
        self.assertIs(driver.i2c, self.bus)
        self.assertEqual(self.bus.writes, [(self.expander_address, b"\x03\x0f")])
        self.assertEqual(main.machine.I2C.call_args.kwargs["sda"].number, 16)
        self.step(driver)
        self.step(driver, 7)
        self.assertEqual(self.bus.starts[-1][2], 0x84)
        main.update_config(restored)
        self.assertIsNot(main.analog_driver, driver)
        self.step(main.analog_driver, 17)
        self.assertFalse(self.bus.reads)
        self.step(main.analog_driver, 7)
        self.assertEqual(self.bus.starts[-1][1:], (0, 0x84))

    def test_no_direct_inputs_skip_polling(self):
        main.driver = Mock()
        main.mqtt = Mock()
        for board in ("Combo2", "Analog", "Analog3", "Combo", "Quadro", "Relay2"):
            with self.subTest(board=board):
                main.config_dict.update(main._build_runtime_config(template(board)))
                main.check_and_publish_inputs()
                main.driver.read_all_inputs.assert_not_called()
                main.mqtt.publish.assert_not_called()

    def test_direct_input_directions(self):
        for board, expected in (("Input", range(8)), ("octal4", range(4)), ("octal3", range(4, 8))):
            with self.subTest(board=board):
                restored = unpack_config(pack_config(template(board)))
                runtime = main._build_runtime_config(restored)
                self.assertEqual(runtime["DIGITAL_INPUT_CHANNELS"], list(expected))

    def test_partial_inputs_ignore_unused_pins_and_refresh_on_reload(self):
        cfg = template("Digital")
        cfg["channels"] = [cfg["channels"][2], cfg["channels"][4]]
        cfg["channels"][0]["channel_type"] = 1
        main.update_config(cfg)
        self.assertEqual(main.config_dict["DIGITAL_INPUT_CHANNELS"], [2])
        main.driver.read_all_inputs = Mock(side_effect=[
            [0, 0, 1, 0, None, None, None, None],
            [1, 0, 1, 0, None, None, None, None],
            [1, 0, 0, 0, None, None, None, None],
        ])
        topic = cfg["mqtt"]["base_topic"] + "/input/3"
        main.check_and_publish_inputs()
        main.check_and_publish_inputs()
        main.mqtt.publish.assert_called_once_with(topic, "1", retain=True)
        main.check_and_publish_inputs()
        main.mqtt.publish.assert_called_with(topic, "0", retain=True)
        self.assertEqual(main.mqtt.publish.call_count, 2)

        cfg["mqtt"]["base_topic"] = "new"
        main.update_config(cfg)
        main.driver.read_all_inputs = Mock(return_value=[1, 0, 0, 0, None, None, None, None])
        main.check_and_publish_inputs()
        main.mqtt.publish.assert_called_with("new/input/3", "0", retain=True)

    def test_i2c_outputs(self):
        main.update_config(self.cfg)
        main.check_and_publish_inputs()
        main.handle_mqtt_command("base/output/3/set", "1")
        main.mqtt.publish.assert_not_called()
        self.assertEqual(self.bus.writes, [(self.expander_address, b"\x03\x0f")])
        for channel in range(5, 9):
            for state in (1, 0):
                main.handle_mqtt_command(f"base/output/{channel}/set", str(state))
                self.assertEqual(self.bus.writes[-1], (self.expander_address, bytes([1, 255 ^ (state << (channel - 1))])))

    def test_gpio_outputs_preserve_mux_and_no_tca(self):
        self.cfg["hardware"]["mode"] = "gpio"
        for ch in self.cfg["channels"][4:]:
            ch["interface_type"] = "01"
        restored = unpack_config(pack_config(self.cfg))
        self.assertEqual(restored["channels"][4]["interface_type"], "01")
        main.update_config(restored)
        self.assertEqual(set(main.driver.gpio_pins), {5, 6, 7, 8})
        for channel, gpio in enumerate((4, 5, 6, 7), 5):
            for state in (True, False):
                main.driver.set_output(channel, state)
                self.assertEqual(Pin.levels[gpio], int(not state))
        # The EEPROM stores the hardware gain as a 32-bit float.
        self.assertAlmostEqual(self.sweep(main.analog_driver)[3], 5, places=6)
        self.assertEqual([addr for addr, data in self.bus.writes], [0x68] * 4)

    def test_live_output_ownership_handoff(self):
        main.update_config(unpack_config(pack_config(self.cfg)))
        self.cfg["hardware"]["mode"] = "gpio"
        for ch in self.cfg["channels"][4:]:
            ch["interface_type"] = "01"
        main.update_config(self.cfg)
        # The previous I2C owner releases all shared lines before GPIO takes over.
        self.assertEqual(self.bus.writes, [(self.expander_address, b"\x03\x0f"),
                                          (self.expander_address, b"\x03\xff")])
        self.bus.writes.clear()
        main.driver.set_output(5, True)
        main.check_and_publish_inputs()
        self.assertFalse(self.bus.writes)
        main.update_config(template())
        self.assertEqual([Pin.modes[p] for p in (4, 5, 6, 7)], [Pin.IN] * 4)
        self.assertEqual(self.bus.writes, [(self.expander_address, b"\x03\x0f")])

    def test_kernel_rejects_unsafe_settings(self):
        hw = self.cfg["hardware"]
        for changes in ({"i2c_sda_pin": 10}, {"adc_i2c_addrs": ["0x49"]}, {"adc_type": 5},
                        {"adc_sampling_rate": 128}, {"mux_settle_ms": -1}, {"i2c_device_addr": "0x68"}):
            with patch.dict(hw, changes), self.assertRaises(ValueError):
                main._build_runtime_config(self.cfg)
        self.cfg["channels"][1]["measurement_range"] = "0b10000001"
        with self.assertRaises(ValueError):
            main._build_runtime_config(self.cfg)
        self.assertFalse(self.bus.writes)

    def test_legacy_eeprom_and_ads_backends(self):
        for board, expected, count in (("Analog", 2, 4), ("Combo", 2, 2), ("Analog3", 5, 8)):
            cfg = template(board)
            packed = pack_config(cfg)
            self.assertEqual(packed[-10:], b"GP\x0a\x0b\x0c\x0d\x0e\x0f\x12\x13")
            for blob, pins in ((packed[:-10], [2, 3]), (packed, [18, 19])):
                restored = unpack_config(blob)
                hw = restored["hardware"]
                self.assertEqual(hw["adc_type"], expected)
                self.assertEqual([hw["gpio_host_pins"][k] for k in ("7", "8")], pins)
                self.assertEqual(pack_config(restored)[:len(packed)-10], packed[:-10])
                bus = Mock()
                bus.readfrom.return_value = b"\x08\x00"
                def read_register(addr, reg, buf):
                    buf[:] = b"\x80\x00" if reg == 1 else b"\x10\x00"
                bus.readfrom_mem_into.side_effect = read_register
                driver = AnalogDriver(bus, restored)
                self.assertEqual(driver.adc_type, expected)
                with patch("time.sleep_us", create=True):
                    values = driver.read_all_analog_channels()
                self.assertEqual(set(values), set(range(count)))
                self.assertNotIn(None, values.values())
                self.assertEqual(bus.readfrom.call_count if expected == 5 else bus.writeto_mem.call_count, count)

    def test_eeprom_extension_and_signed_offsets(self):
        for delay in (0, 30, 500):
            self.cfg["hardware"]["mux_settle_ms"] = delay
            self.cfg["channels"][0]["adc_offset"] = -0.125
            blob = pack_config(self.cfg)
            self.assertLessEqual(len(blob), main.EEPROM_CONFIG_MAX_PACKED)
            self.assertEqual(blob[-15:-13], b"GP")
            self.assertEqual(blob[-5:], b"AD\x03" + delay.to_bytes(2, "big"))
            restored = unpack_config(blob)
            self.assertEqual(restored["hardware"]["gpio_host_pins"], self.cfg["hardware"]["gpio_host_pins"])
            self.assertEqual(restored["hardware"]["mux_settle_ms"], delay)
            self.assertEqual(restored["channels"][0]["adc_offset"], -0.125)
            self.assertEqual(unpack_config(blob[:-5])["hardware"]["adc_type"], 3)
            with self.assertRaises(ValueError):
                unpack_config(blob[:-1])
        cfg = template("Analog")
        cfg["channels"][0]["adc_offset"] = 40
        self.assertEqual(unpack_config(pack_config(cfg))["channels"][0]["adc_offset"], 40)

    def test_reserved_and_mismatched_types(self):
        for adc_type in (0, 1, 2, 4, 5, 6, 7):
            self.cfg["hardware"]["adc_type"] = adc_type
            with self.assertRaises(ValueError):
                AnalogDriver(self.bus, self.cfg)
            with self.assertRaises(ValueError):
                pack_config(self.cfg)
        self.assertFalse(self.bus.writes)

    def test_forge_template_validation_and_serial(self):
        editor = forge.Configurator()
        self.assertTrue(editor.load_config(str(FORGE / "Combo2.json")))
        cfg = editor.config
        self.assertEqual([ch.name for ch in cfg.channels], ["AIN0", "AIN1", "AIN2", "AIN3", "Relay 1", "Relay 2", "DO1", "DO2"])
        with patch("builtins.open", unittest.mock.mock_open()) as output:
            self.assertTrue(editor.save_config("test.json"))
            saved = json.loads("".join(call.args[0] for call in output().write.call_args_list))
        self.assertEqual(saved, self.cfg)
        port = forge.serial.Serial.return_value
        port.in_waiting = 1
        response = "<START>" + json.dumps(unpack_config(pack_config(saved))) + "<END>"
        port.read.side_effect = [bytes([b]) for b in response.encode()]
        with patch("builtins.input", return_value="test"):
            self.assertTrue(editor.send_to_pi())
        sent = json.loads(port.write.call_args.args[0][7:-6])
        self.assertEqual(sent["hardware"], saved["hardware"])
        self.assertEqual(pack_config(sent), pack_config(saved))
        port.read.side_effect = [bytes([b]) for b in b"<START>{}<END>"]
        with patch("builtins.input", return_value="test"):
            self.assertFalse(editor.send_to_pi())
        for code in ("0b10000001", "0b10100001"):
            self.cfg["channels"][0]["measurement_range"] = code
            with patch("builtins.open", unittest.mock.mock_open(read_data=json.dumps(self.cfg))):
                self.assertFalse(editor.load_config("invalid.json"))
            self.assertIs(editor.config, cfg)
            with patch.object(cfg.channels[0], "measurement_range", code), patch("builtins.open"):
                self.assertFalse(editor.save_config("invalid.json"))
                self.assertFalse(editor.send_to_pi())
        for field, value in (("adc_type", 5), ("adc_sampling_rate", 128), ("i2c_scl_pin", 11)):
            with patch.object(cfg.hardware, field, value), self.assertRaises(ValueError):
                cfg.validate_adc_config()
        for name in ("Analog", "Analog3", "Combo"):
            self.assertTrue(editor.load_config(str(FORGE / (name + ".json"))))
            self.assertNotIn("adc_type", editor._export_hardware())
            self.assertNotIn("mux_settle_ms", editor._export_hardware())

    def test_forge_creation_and_editing(self):
        for mode in ("1", "2"):
            editor = forge.Configurator()
            answers = ["4", "2", "5"] + [""] * 6 + [mode] + [""] * (5 if mode == "1" else 6)
            answers += ["15", "12", "", "2", "Sensor B", "6", "-0.2", ""]
            with patch("builtins.input", side_effect=answers):
                cfg = editor.create_new_config()
            cfg.validate_adc_config()
            expected_pins = {1: 8, 2: 9, 3: 10, 4: 11, 5: 4, 6: 5, 7: 6, 8: 7}
            self.assertEqual(cfg.hardware.gpio_host_pins, expected_pins)
            self.assertEqual((cfg.hardware.i2c_sda_pin, cfg.hardware.i2c_scl_pin), (16, 15))
            self.assertEqual(editor._export_hardware()["gpio_host_pins"], self.cfg["hardware"]["gpio_host_pins"])
            self.assertEqual(cfg.hardware.adc_sampling_rate, 15)
            self.assertEqual(cfg.hardware.mux_settle_ms, 12)
            self.assertEqual(cfg.channels[1].measurement_range, "0b00100011")
            self.assertEqual(cfg.channels[1].adc_offset, -0.2)
            self.assertEqual(cfg.channels[4].interface_type, "01" if mode == "1" else "11")


if __name__ == "__main__":
    unittest.main()
