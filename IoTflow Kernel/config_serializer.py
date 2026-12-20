# MIT License
#
# Copyright (c) 2025 makethingshappy,
#               2025 Arshia Keshvari (@TeslaNeuro)
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""
==============================================================
 Configuration Serializer & Deserializer
--------------------------------------------------------------
 This module provides efficient binary serialization and
 deserialization for IoTextra firmware configuration data.
 The format is compact, deterministic, and EEPROM-safe.

 Author: Arshia Keshvari
 Role: Independent Developer, Engineer, and Project Author
 Last Updated: 2026/12/19
==============================================================
"""

import struct

# Legacy GPIO host pins were packed as two 4-bit values per byte, which
# cannot represent GPIO numbers above 15 (for example GP18 became GP2).
# New payloads keep that 4-byte nibble block so older firmware can still
# read the rest of the config, then append a full-byte GPIO map.
GPIO_EXT_MAGIC = b"GP"
GPIO_HOST_PIN_COUNT = 8
ADC_EXT_MAGIC = b"AD"
ADC_TYPES = ("TLA2022", "ADS1100", "ADS1115", "MCP3421", "MCP3423", "ADS7828", "LTC2309")
COMBO2 = "IoTextra Combo2"
DEFAULT_MUX_SETTLE_MS = 30


def default_adc_type(mezzanine):
    if mezzanine == COMBO2:
        return 3
    if mezzanine in ("IoTextra Analog 3", "IoTextra Analog V3"):
        return 5
    if mezzanine in ("IoTextra Analog", "IoTextra Analog 2", "IoTextra Combo"):
        return 2
    return None


def resolve_adc_type(mezzanine, adc_type):
    """Keep the old ADS1115 fallback for custom boards, never for explicit types."""
    expected = default_adc_type(mezzanine)
    if expected is None:
        expected = 2
    if adc_type is None:
        return expected
    if type(adc_type) is not int or not 0 <= adc_type < len(ADC_TYPES):
        raise ValueError("Invalid ADC type")
    if adc_type != expected:
        raise ValueError("Unsupported ADC for {}: {}".format(mezzanine, ADC_TYPES[adc_type]))
    return adc_type

# ----------------------------
# Helpers
# ----------------------------

def pack_string(s: str) -> bytes:
    b = s.encode("utf-8")
    if len(b) > 255:
        raise ValueError("String too long for 1-byte length prefix")
    return struct.pack("B", len(b)) + b


def unpack_string(buf: bytes, offset: int):
    length = buf[offset]
    s = buf[offset+1:offset+1+length].decode("utf-8")
    return s, offset+1+length


def _gpio_host_pin_value(pins, host_pin):
    """Read a host-pin GPIO from int or str keys (Forge JSON uses strings)."""
    if str(host_pin) in pins:
        return int(pins[str(host_pin)])
    return int(pins[host_pin])


def _pack_legacy_gpio_nibbles(pins) -> bytes:
    """Pack 8 host GPIOs as 4 bytes of 4-bit values (legacy EEPROM format)."""
    out = bytearray()
    for i in range(0, GPIO_HOST_PIN_COUNT, 2):
        high = _gpio_host_pin_value(pins, i + 1) & 0x0F
        low = _gpio_host_pin_value(pins, i + 2) & 0x0F
        out.append((high << 4) | low)
    return bytes(out)


def _pack_full_gpio_bytes(pins) -> bytes:
    """Pack 8 host GPIOs as one byte each (GPIO 0-255)."""
    out = bytearray()
    for i in range(1, GPIO_HOST_PIN_COUNT + 1):
        out.append(_gpio_host_pin_value(pins, i) & 0xFF)
    return bytes(out)


def _unpack_legacy_gpio_nibbles(buf: bytes, offset: int):
    """Unpack the original 4-byte / 4-bit GPIO host-pin block."""
    gpio = {}
    for i in range(0, GPIO_HOST_PIN_COUNT, 2):
        packed = buf[offset]
        offset += 1
        gpio[str(i + 1)] = (packed >> 4) & 0x0F
        gpio[str(i + 2)] = packed & 0x0F
    return gpio, offset


def _unpack_gpio_extension(buf: bytes, offset: int):
    """
    Read the optional full-byte GPIO trailer written by current firmware.

    Returns (gpio_map or None, new_offset). Older EEPROM payloads have no
    trailer, so the caller keeps the legacy 4-bit values.
    """
    magic_len = len(GPIO_EXT_MAGIC)
    needed = magic_len + GPIO_HOST_PIN_COUNT
    if offset + needed > len(buf):
        return None, offset
    if buf[offset:offset + magic_len] != GPIO_EXT_MAGIC:
        return None, offset
    offset += magic_len
    gpio = {}
    for i in range(1, GPIO_HOST_PIN_COUNT + 1):
        gpio[str(i)] = buf[offset]
        offset += 1
    return gpio, offset

# ----------------------------
# Serializer (optimized)
# ----------------------------

def pack_config(cfg: dict) -> bytes:
    out = bytearray()
    mezzanine = cfg["mezzanine_type"].strip()
    combo2 = mezzanine == COMBO2

    # module & mezzanine
    out += pack_string(cfg["module_type"])
    out += pack_string(cfg["mezzanine_type"])

    # channels
    channels = cfg["channels"]
    out += struct.pack("B", len(channels))
    for ch in channels:
        out += pack_string(ch["name"])
        out += struct.pack(
            "BBBB",
            int(ch["channel_type"]),
            int(ch["interface_type"]),
            ch["channel_number"],
            ch["actions"]
        )
        
        # Channel fields presence flag
        ch_fields_mask = 0
        if "measurement_range" in ch: ch_fields_mask |= 0x01
        if "adc_hardware_gain" in ch: ch_fields_mask |= 0x02
        if "shunt_resistance" in ch: ch_fields_mask |= 0x04
        if "adc_offset" in ch: ch_fields_mask |= 0x08
        # sampled-mode channel fields
        if ch.get("fgnd_gpio") is not None: ch_fields_mask |= 0x10
        if ch.get("out_gpio") is not None: ch_fields_mask |= 0x20
        out += struct.pack("B", ch_fields_mask)

        # Pack channel fields
        if ch_fields_mask & 0x01:
            out += struct.pack("B", int(ch["measurement_range"], 2))
        if ch_fields_mask & 0x02:
            # 4-byte float
            out += struct.pack(">f", float(ch["adc_hardware_gain"]))
        if ch_fields_mask & 0x04:
            # 2-byte fixed point
            shunt = int(ch["shunt_resistance"] * 1000)
            out += struct.pack(">H", shunt)
        if ch_fields_mask & 0x08:
            # 2-byte fixed point
            if combo2:
                offset_val = round(ch["adc_offset"] * 1000)
                if not -32768 <= offset_val <= 32767:
                    raise ValueError("Combo2 offset outside signed milliscale range")
                out += struct.pack(">h", offset_val)
            else:
                out += struct.pack(">H", int(ch["adc_offset"] * 1000))
        #   0x10 fgnd_gpio  -> ISO1211 sampled-mode DI
        #   0x20 out_gpio   -> ISO1211 sampled-mode DI
        if ch_fields_mask & 0x10:
            out += struct.pack("B", int(ch["fgnd_gpio"]) & 0xFF)
        if ch_fields_mask & 0x20:
            out += struct.pack("B", int(ch["out_gpio"]) & 0xFF)


    # network
    out += pack_string(cfg["network"]["wifi_ssid"])
    out += pack_string(cfg["network"]["wifi_password"])

    # mqtt
    mqtt = cfg["mqtt"]
    out += pack_string(mqtt["broker"])
    out += struct.pack(">H", mqtt["port"])
    out += pack_string(mqtt["client_id"])
    out += pack_string(mqtt["base_topic"])

    # hardware
    hw = cfg["hardware"]
    out += pack_string(hw["mode"])

    # Pack bus id, SDA/SCL, device addr and EEPROM addr
    out += struct.pack(
        "BBBBB",
        hw["i2c_bus_id"],
        hw["i2c_sda_pin"],
        hw["i2c_scl_pin"],
        int(hw["i2c_device_addr"], 16),
        int(hw["eeprom_i2c_addr"], 16)
    )
    # Pack eeprom_size as 2-byte unsigned (big-endian) to support sizes >255
    out += struct.pack(">H", int(hw.get("eeprom_size", 0)))

    # GPIO pins (legacy: pack 2 per byte, 4 bits each)
    gpio_pins = hw["gpio_host_pins"]
    out += _pack_legacy_gpio_nibbles(gpio_pins)

    # ADC addresses
    adc_addrs = hw.get("adc_i2c_addrs", [])
    out += struct.pack("B", len(adc_addrs))
    for addr in adc_addrs:
        out += struct.pack("B", int(addr, 16))

    # ADC sampling rate (Hz) as 2-byte unsigned (big-endian). Optional.
    out += struct.pack(">H", int(hw.get("adc_sampling_rate", 4 if combo2 else 0)))

    # pin config + status interval (1 byte interval)
    out += struct.pack("BB", int(cfg["pin_config"], 2), min(cfg["status_update_interval_s"], 255))

    # Full-byte GPIO map so host pins above 15 (AP6/AP7 = GP18/GP19) round-trip.
    # Appended after the legacy payload so older unpackers ignore it.
    out += GPIO_EXT_MAGIC
    out += _pack_full_gpio_bytes(gpio_pins)

    # Optional suffix, never inserted into the legacy fields or the GP trailer.
    if combo2 or hw.get("adc_type") is not None:
        adc_type = resolve_adc_type(mezzanine, hw.get("adc_type"))
        settle = hw.get("mux_settle_ms", DEFAULT_MUX_SETTLE_MS) if combo2 else 0
        if type(settle) is not int or not 0 <= settle <= 65535:
            raise ValueError("Invalid mux_settle_ms")
        out += ADC_EXT_MAGIC
        out += struct.pack(">BH", adc_type, settle)

    return bytes(out)

# ----------------------------
# Deserializer (optimized)
# ----------------------------

def unpack_config(buf: bytes) -> dict:
    offset = 0
    cfg = {}

    # module + mezzanine
    cfg["module_type"], offset = unpack_string(buf, offset)
    cfg["mezzanine_type"], offset = unpack_string(buf, offset)
    mezzanine = cfg["mezzanine_type"].strip()
    combo2 = mezzanine == COMBO2

    # channels
    num_channels = buf[offset]; offset += 1
    cfg["channels"] = []
    for _ in range(num_channels):
        name, offset = unpack_string(buf, offset)
        ch_type, if_type, ch_num, actions = struct.unpack_from("BBBB", buf, offset)
        offset += 4

        ch = {
            "name": name,
            "channel_type": str(ch_type),
            "interface_type": "01" if combo2 and if_type == 1 else str(if_type),
            "channel_number": ch_num,
            "actions": actions
        }

        ch_fields_mask = buf[offset]; offset += 1
        if ch_fields_mask & 0x01:
            ch["measurement_range"] = "0b" + "{:08b}".format(buf[offset])
            offset += 1
        if ch_fields_mask & 0x02:
            gain = struct.unpack_from(">f", buf, offset)[0]
            ch["adc_hardware_gain"] = gain
            offset += 4
        if ch_fields_mask & 0x04:
            shunt = struct.unpack_from(">H", buf, offset)[0] / 1000.0
            ch["shunt_resistance"] = shunt
            offset += 2
        if ch_fields_mask & 0x08:
            offset_val = struct.unpack_from(">h" if combo2 else ">H", buf, offset)[0] / 1000.0
            ch["adc_offset"] = offset_val
            offset += 2
        #   0x10 fgnd_gpio  -> ISO1211 sampled-mode DI
        #   0x20 out_gpio   -> ISO1211 sampled-mode DI
        if ch_fields_mask & 0x10:
            ch["fgnd_gpio"] = buf[offset]
            offset += 1
        if ch_fields_mask & 0x20:
            ch["out_gpio"] = buf[offset]
            offset += 1

        cfg["channels"].append(ch)

    # network
    ssid, offset = unpack_string(buf, offset)
    pwd, offset = unpack_string(buf, offset)
    cfg["network"] = {"wifi_ssid": ssid, "wifi_password": pwd}

    # mqtt
    broker, offset = unpack_string(buf, offset)
    port = struct.unpack_from(">H", buf, offset)[0]; offset += 2
    client_id, offset = unpack_string(buf, offset)
    base_topic, offset = unpack_string(buf, offset)
    cfg["mqtt"] = {
        "broker": broker,
        "port": port,
        "client_id": client_id,
        "base_topic": base_topic
    }

    # hardware
    mode, offset = unpack_string(buf, offset)
    bus_id, sda, scl, dev_addr, eeprom_addr = struct.unpack_from("BBBBB", buf, offset)
    offset += 5
    # eeprom_size stored as 2-byte unsigned big-endian
    eeprom_size = struct.unpack_from(">H", buf, offset)[0]; offset += 2

    # GPIO unpack (legacy 2 per byte, 4 bits each)
    gpio, offset = _unpack_legacy_gpio_nibbles(buf, offset)

    # ADC addresses
    num_adcs = buf[offset]; offset += 1
    adc_addrs = []
    for _ in range(num_adcs):
        addr = buf[offset]; offset += 1
        adc_addrs.append(hex(addr))
        
    # ADC sampling rate (2 bytes)
    adc_sampling_rate = struct.unpack_from(">H", buf, offset)[0]; offset += 2

    cfg["hardware"] = {
        "mode": mode,
        "i2c_bus_id": bus_id,
        "i2c_sda_pin": sda,
        "i2c_scl_pin": scl,
        "i2c_device_addr": hex(dev_addr),
        "eeprom_i2c_addr": hex(eeprom_addr),
        "eeprom_size": eeprom_size,
        "gpio_host_pins": gpio,
        "adc_i2c_addrs": adc_addrs,
        "num_of_adcs": num_adcs,
        "adc_sampling_rate": adc_sampling_rate
    }

    # pin config + status interval
    pin_cfg, status_int = struct.unpack_from("BB", buf, offset); offset += 2
    cfg["pin_config"] = "0b" + "{:08b}".format(pin_cfg)
    cfg["status_update_interval_s"] = status_int

    # Prefer the full-byte GPIO trailer when present (configs saved after this fix).
    gpio_ext, offset = _unpack_gpio_extension(buf, offset)
    if gpio_ext is not None:
        cfg["hardware"]["gpio_host_pins"] = gpio_ext

    adc_type = default_adc_type(mezzanine)
    settle = DEFAULT_MUX_SETTLE_MS
    if buf[offset:offset + 2] == ADC_EXT_MAGIC:
        if offset + 5 > len(buf):
            raise ValueError("Truncated ADC extension")
        adc_type, settle = struct.unpack_from(">BH", buf, offset + 2)
        resolve_adc_type(mezzanine, adc_type)
    if adc_type is not None:
        cfg["hardware"]["adc_type"] = adc_type
    if combo2:
        cfg["hardware"]["mux_settle_ms"] = settle

    return cfg
