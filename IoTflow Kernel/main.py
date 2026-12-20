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
--------------
Main Firmware
--------------
This is the main MicroPython firmware for the IoTextra hardware modules. 
It handles:
- EEPROM-based configuration storage
- I/O control via IotDriver (GPIO/I2C)
- Analog sensor readings via AnalogDriver
- Wi-Fi connectivity
- MQTT communication with broker
- Serial communication for configuration updates and queries

Author: Arshia Keshvari
Role: Independent Developer, Engineer, and Project Author
Last Updated: 2026-07-18
"""

import time
import machine
import sys
import os
import uselect
import ujson
import struct
import config
from iot_driver import IotDriver
from mqtt_manager import MqttManager
from EEPROM_driver import EEPROM
from config_serializer import COMBO2, DEFAULT_MUX_SETTLE_MS, pack_config, unpack_config, resolve_adc_type
from analog_driver import AnalogDriver
from iso1211_driver import Iso1211Driver

# Constants for EEPROM
EEPROM_ADDR = config.EEPROM_I2C_ADDR  # 0x57
EEPROM_SIZE = config.EEPROM_SIZE      # 1024
EEPROM_OCTAL3_STATE_ADDR = config.EEPROM_OCTAL3_STATE_ADDR  # 0x3F0
# Max packed config length so payload stays below the Octal3 state page
EEPROM_CONFIG_MAX_PACKED = EEPROM_OCTAL3_STATE_ADDR - 2  # 0x3EE
OCTAL3_STATE_MAGIC = b'O3'
OCTAL3_STATE_VERSION = 0x01
OCTAL3_NSLEEP_HOST_PIN = 6  # Fixed Octal3 host-pin role (AP5)
DEBUG = False  # Disable debug prints to reduce serial noise

os.dupterm(None, 0)

# Serial communication markers
START_MARKER = "<START>"
END_MARKER = "<END>"


def _configured_digital_inputs(channels, pin_config):
    """Zero-based direct inputs only. Sampled ISO1211 inputs have their own driver."""
    inputs = set()
    for channel in channels:
        if channel.get('channel_type') not in ('1', 1):
            continue
        index = int(channel['channel_number'])
        if 0 <= index < 8 and pin_config & (1 << index):
            inputs.add(index)
    return sorted(inputs)


driver = None
analog_driver = None
iso1211_driver = None
mqtt = None
eeprom = None
last_input_state = None
last_analog_values = {}  # Track last published analog values for deadband filtering
buffer = ''
config_dict = {
    'MEZZANINE_TYPE': config.MEZZANINE_TYPE,
    'WIFI_SSID': config.WIFI_SSID,
    'WIFI_PASSWORD': config.WIFI_PASSWORD,
    'MQTT_BROKER': config.MQTT_BROKER,
    'MQTT_PORT': config.MQTT_PORT,
    'MQTT_CLIENT_ID': config.MQTT_CLIENT_ID,
    'MQTT_BASE_TOPIC': config.MQTT_BASE_TOPIC,
    'HARDWARE_MODE': config.HARDWARE_MODE,
    'I2C_BUS_ID': config.I2C_BUS_ID,
    'I2C_SDA_PIN': config.I2C_SDA_PIN,
    'I2C_SCL_PIN': config.I2C_SCL_PIN,
    'I2C_DEVICE_ADDR': config.I2C_DEVICE_ADDR,
    'GPIO_HOST_PINS': config.GPIO_HOST_PINS,
    'PIN_CONFIG': config.PIN_CONFIG,
    'DIGITAL_INPUT_CHANNELS': _configured_digital_inputs(config.CHANNELS, config.PIN_CONFIG),
    'STATUS_UPDATE_INTERVAL_S': config.STATUS_UPDATE_INTERVAL_S,
    'HARDWARE': {
        'adc_i2c_addrs': [hex(addr) for addr in config.ADC_I2C_ADDRS],
        'adc_sampling_rate': config.ADC_SAMPLING_RATE,
        'adc_type': getattr(config, 'ADC_TYPE', None),
        'mux_settle_ms': getattr(config, 'MUX_SETTLE_MS', DEFAULT_MUX_SETTLE_MS),
        'gpio_host_pins': config.GPIO_HOST_PINS,
        'mode': config.HARDWARE_MODE,
        'i2c_sda_pin': config.I2C_SDA_PIN,
        'i2c_scl_pin': config.I2C_SCL_PIN,
        'i2c_device_addr': hex(config.I2C_DEVICE_ADDR),
    },
    'channels': config.CHANNELS,
}

def send_data_back(data):
    """Send JSON data back over serial with markers."""
    try:
        json_str = ujson.dumps(data)
        sys.stdout.write(f"{START_MARKER}{json_str}{END_MARKER}\n")
        # sys.stdout.flush()
    except Exception as e:
        if DEBUG:
            print("Error serializing/sending data:", e)

# Latching hybrid: host-pin position -> logical GPIO channel (fixed board role).
# Octal3: host pins 1-4 are CH5-8 digital inputs.
# IoTextra Relay: host pins 1-4 are CH1-4 SPST GPIO outputs (RS1-RS4).
_OCTAL3_GPIO_HOST_PIN_TO_CHANNEL = {1: 5, 2: 6, 3: 7, 4: 8}
_RELAY_GPIO_HOST_PIN_TO_CHANNEL = {1: 1, 2: 2, 3: 3, 4: 4}


def _is_octal3_mezzanine(mezzanine_type=None):
    mt = mezzanine_type if mezzanine_type is not None else config_dict.get('MEZZANINE_TYPE', '')
    # Exact name only. IoTextra Octal4 is a standard 4DI+4DO expander board.
    return (mt or '').strip() == 'IoTextra Octal3'


def _is_relay_mezzanine(mezzanine_type=None):
    mt = mezzanine_type if mezzanine_type is not None else config_dict.get('MEZZANINE_TYPE', '')
    # Exact name only. IoTextra Relay2 is a standard TCA9534 4-output board.
    return (mt or '').strip() == 'IoTextra Relay'


def _uses_latching_relays(mezzanine_type=None):
    return _is_octal3_mezzanine(mezzanine_type) or _is_relay_mezzanine(mezzanine_type)


def _octal3_channels_from_pin_config(pin_config):
    """Logical latching-output channels from pin_config (bit 0 = output), capped at 4."""
    if _is_relay_mezzanine():
        # RL1-RL4 are fixed as CH5-8; CH1-4 are RS1-RS4 GPIO SPST.
        return [5, 6, 7, 8]
    channels = []
    for i in range(8):
        if ((pin_config >> i) & 0x01) == 0:
            channels.append(i + 1)
            if len(channels) >= 4:
                break
    return channels


def _host_pin_lookup(host_pins, position):
    """Look up a host-pin GPIO by int or str key (Forge/EEPROM use string keys)."""
    if position in host_pins:
        return host_pins[position]
    return host_pins.get(str(position))


def _is_combo2():
    return (config_dict.get('MEZZANINE_TYPE') or '').strip() == COMBO2


def _validate_combo2(hw, pin_config, channels):
    """Reject unsafe pin ownership before writing EEPROM or configuring any outputs."""
    from mcp3421 import MCP3421
    resolve_adc_type(COMBO2, hw.get('adc_type'))
    if pin_config != 0x0F or hw['mode'] not in ('gpio', 'i2c'):
        raise ValueError("Invalid Combo2 output configuration")
    if hw['mode'] == 'i2c':
        addr = int(hw['i2c_device_addr'], 16)
        if not (0x20 <= addr <= 0x27 or 0x38 <= addr <= 0x3F):
            raise ValueError("Invalid TCA9534/A address")
    rate = hw.get('adc_sampling_rate', 4)
    if hw.get('adc_i2c_addrs') != ['0x68'] or type(rate) is not int or rate not in MCP3421.RATES:
        raise ValueError("Invalid MCP3421 address or rate")
    settle = hw.get('mux_settle_ms', DEFAULT_MUX_SETTLE_MS)
    if type(settle) is not int or not 0 <= settle <= 65535:
        raise ValueError("Invalid mux settling time")
    pins = [hw['i2c_sda_pin'], hw['i2c_scl_pin']]
    for position in range(3, 9 if hw['mode'] == 'gpio' else 5):
        pins.append(int(_host_pin_lookup(hw['gpio_host_pins'], position)))
    if len(set(pins)) != len(pins) or min(pins) < 0 or max(pins) > 255:
        raise ValueError("Invalid or conflicting Combo2 GPIOs")
    if sorted(ch['channel_number'] for ch in channels) != list(range(8)):
        raise ValueError("Combo2 requires eight unique channels")
    for ch in channels:
        analog = ch['channel_number'] < 4
        if int(ch['channel_type']) != (2 if analog else 1):
            raise ValueError("Invalid Combo2 channel role")
        if analog:
            if int(ch['measurement_range'], 2) not in (1, 2, 3, 33, 34, 35):
                raise ValueError("Invalid Combo2 measurement range")
            if not (abs(ch.get('adc_hardware_gain', 0.2048) - 0.2048) < 1e-7 and
                    abs(ch.get('shunt_resistance', 0.249) - 0.249) < 1e-7):
                raise ValueError("Invalid Combo2 gain or shunt")


def _initialize_analog_driver(i2c):
    """Create a fresh ADC driver from the active hardware and channel settings."""
    return AnalogDriver(i2c, {
        'mezzanine_type': config_dict['MEZZANINE_TYPE'],
        'channels': config_dict['channels'],
        'hardware': config_dict['HARDWARE'],
    })


def _octal3_gpio_and_nsleep(host_pins):
    """
    Translate host-pin table (position 1-8 -> MCU GPIO) into the
    gpio_host_pins + nsleep_pin IotDriver expects for latching hybrid boards.
    """
    mapping = (
        _RELAY_GPIO_HOST_PIN_TO_CHANNEL if _is_relay_mezzanine()
        else _OCTAL3_GPIO_HOST_PIN_TO_CHANNEL
    )
    gpio_host_pins = {}
    for host_pin, channel in mapping.items():
        pin = _host_pin_lookup(host_pins, host_pin)
        if pin is not None:
            gpio_host_pins[channel] = pin
    nsleep_pin = _host_pin_lookup(host_pins, OCTAL3_NSLEEP_HOST_PIN)
    return gpio_host_pins, nsleep_pin


def _build_iot_driver_kwargs(iso1211_channel_numbers):
    """Build shared IotDriver constructor kwargs, including latching hybrid when applicable."""
    gpio_host_pins = config_dict['GPIO_HOST_PINS']
    nsleep_pin = None
    octal3_channels = None
    if _is_combo2():
        # IotDriver creates a Pin for every GPIO entry. AP2/AP3 belong only
        # to the mux; AP0/AP1 aren't digital inputs on this mezzanine.
        gpio_host_pins = {
            pos: _host_pin_lookup(gpio_host_pins, pos) for pos in range(5, 9)
        } if config_dict['HARDWARE_MODE'] == 'gpio' else {}
    elif _uses_latching_relays():
        gpio_host_pins, nsleep_pin = _octal3_gpio_and_nsleep(gpio_host_pins)
        octal3_channels = _octal3_channels_from_pin_config(config_dict['PIN_CONFIG'])
    return {
        'bus_id': config_dict['I2C_BUS_ID'],
        'sda_pin': config_dict['I2C_SDA_PIN'],
        'scl_pin': config_dict['I2C_SCL_PIN'],
        'device_address': config_dict['I2C_DEVICE_ADDR'],
        'gpio_host_pins': gpio_host_pins,
        'pin_config': config_dict['PIN_CONFIG'],
        'hardware_mode': config_dict['HARDWARE_MODE'],
        'iso1211_channels': iso1211_channel_numbers,
        'nsleep_pin': nsleep_pin,
        'octal3_channels': octal3_channels,
    }


def read_octal3_output_state(eeprom_dev):
    """Read Octal3 output bitmask from EEPROM, or None if missing/invalid."""
    try:
        raw = eeprom_dev.read_bytes(EEPROM_OCTAL3_STATE_ADDR, 4)
        if raw[0:2] != OCTAL3_STATE_MAGIC or raw[2] != OCTAL3_STATE_VERSION:
            return None
        return raw[3]
    except Exception as e:
        if DEBUG:
            print("Error reading Octal3 output state from EEPROM:", e)
        return None


def write_octal3_output_state(eeprom_dev, bitmask):
    """Persist Octal3 output bitmask to the reserved EEPROM page."""
    try:
        payload = OCTAL3_STATE_MAGIC + bytes([OCTAL3_STATE_VERSION, bitmask & 0xFF])
        eeprom_dev.write_bytes(EEPROM_OCTAL3_STATE_ADDR, payload)
        if DEBUG:
            print("Wrote Octal3 output state to EEPROM:", hex(bitmask & 0xFF))
        return True
    except Exception as e:
        if DEBUG:
            print("Error writing Octal3 output state to EEPROM:", e)
        return False


def restore_octal3_output_states(publish=True):
    """Load Octal3 states from EEPROM into RAM and optionally publish MQTT (no re-pulse)."""
    global driver, eeprom, mqtt
    if not driver or not getattr(driver, 'is_octal3', False) or not eeprom:
        return
    bitmask = read_octal3_output_state(eeprom)
    if bitmask is None:
        bitmask = 0
    driver.load_octal3_states(bitmask)
    if publish and mqtt:
        for channel in sorted(driver.octal3_channels):
            state = bool(driver.get_output(channel))
            topic = f"{config_dict['MQTT_BASE_TOPIC']}/output/{channel}/state"
            mqtt.publish(topic, str(int(state)), retain=True)
    if DEBUG:
        print("Restored Octal3 output states from EEPROM:", hex(bitmask))


def _build_runtime_config(new_config):
    """Convert a restored Forge configuration to runtime settings without touching hardware."""
    hardware = new_config['hardware']
    network = new_config['network']
    mqtt_config = new_config['mqtt']
    mezzanine = new_config.get('mezzanine_type', '')
    pin_config = int(new_config['pin_config'], 2)
    channels = new_config.get('channels', [])
    if mezzanine.strip() == COMBO2:
        _validate_combo2(hardware, pin_config, channels)
    return {
        'MEZZANINE_TYPE': mezzanine,
        'WIFI_SSID': network['wifi_ssid'],
        'WIFI_PASSWORD': network['wifi_password'],
        'MQTT_BROKER': mqtt_config['broker'],
        'MQTT_PORT': mqtt_config['port'],
        'MQTT_CLIENT_ID': mqtt_config['client_id'],
        'MQTT_BASE_TOPIC': mqtt_config['base_topic'],
        'HARDWARE_MODE': hardware['mode'],
        'I2C_BUS_ID': hardware['i2c_bus_id'],
        'I2C_SDA_PIN': hardware['i2c_sda_pin'],
        'I2C_SCL_PIN': hardware['i2c_scl_pin'],
        'I2C_DEVICE_ADDR': int(hardware['i2c_device_addr'], 16),
        'GPIO_HOST_PINS': hardware['gpio_host_pins'],
        'PIN_CONFIG': pin_config,
        'DIGITAL_INPUT_CHANNELS': _configured_digital_inputs(channels, pin_config),
        'STATUS_UPDATE_INTERVAL_S': new_config['status_update_interval_s'],
        'channels': channels,
        'HARDWARE': hardware,
    }


def _initialize_i2c():
    """Open the bus using the currently selected runtime settings."""
    return machine.I2C(
        config_dict['I2C_BUS_ID'],
        scl=machine.Pin(config_dict['I2C_SCL_PIN']),
        sda=machine.Pin(config_dict['I2C_SDA_PIN']),
        freq=400000
    )


def update_config(new_config):
    """Apply the new settings and immediately reinitialize drivers and MQTT."""
    global driver, mqtt, analog_driver, iso1211_driver, last_input_state
    try:
        runtime_config = _build_runtime_config(new_config)
        if _is_combo2():
            if (runtime_config['MEZZANINE_TYPE'].strip() == COMBO2 and
                    config_dict['HARDWARE_MODE'] == 'i2c' and
                    runtime_config['HARDWARE_MODE'] == 'gpio' and driver and driver.i2c):
                # AP4–AP7 share the expander lines. Release the previous I2C
                # owner's outputs before handing them to the MCU GPIO driver.
                driver.i2c.writeto(driver.device_address, bytes([driver.CONFIG_REGISTER, 0xFF]))
            # Release the previous MCU outputs before changing pin ownership.
            positions = range(3, 9 if config_dict['HARDWARE_MODE'] == 'gpio' else 5)
            for pos in positions:
                machine.Pin(int(_host_pin_lookup(config_dict['GPIO_HOST_PINS'], pos)), machine.Pin.IN)
            analog_driver = None
        
        config_dict.update(runtime_config)
        last_input_state = None
        i2c = _initialize_i2c()
        
        iso1211_channel_numbers = _build_iso1211_channel_set(config_dict.get('channels', []))

        # Reinitialize IotDriver
        driver = IotDriver(**_build_iot_driver_kwargs(iso1211_channel_numbers))
        restore_octal3_output_states(publish=False)
        
        analog_driver = _initialize_analog_driver(i2c)

        # Reinitialize ISO1211 sampled-mode DI driver.
        # SAFETY: constructing this de-asserts every fgnd_gpio (TLP188 OFF) first.
        if iso1211_driver:
            iso1211_driver.deassert_all()
        iso1211_driver = Iso1211Driver(
            i2c,
            config_dict['I2C_DEVICE_ADDR'],
            config_dict['GPIO_HOST_PINS'],
            config_dict.get('channels', [])
        )

        # Reinitialize MqttManager
        if mqtt:
            mqtt.client.disconnect()
        mqtt = MqttManager(
            config_dict['MQTT_CLIENT_ID'],
            config_dict['MQTT_BROKER'],
            config_dict['MQTT_PORT'],
            command_callback=handle_mqtt_command
        )
        if MqttManager.is_wifi_connected() and mqtt.connect():
            command_topic = f"{config_dict['MQTT_BASE_TOPIC']}/output/+/set"
            mqtt.subscribe(command_topic)
            mqtt.publish(f"{config_dict['MQTT_BASE_TOPIC']}/status", "online", retain=True)
            restore_octal3_output_states(publish=True)
        if DEBUG:
            print("Configuration updated and driver/mqtt reinitialized")
    except Exception as e:
        if DEBUG:
            print("Error updating configuration:", e)

def handle_mqtt_command(topic, msg):
    """Callback function to process incoming MQTT commands."""
    try:
        topic_str = topic.decode('utf-8') if isinstance(topic, bytes) else topic
        msg_str = msg.decode('utf-8') if isinstance(msg, bytes) else msg
        parts = topic_str.split('/')
        if len(parts) >= 3 and parts[-1] == "set" and parts[-3] == "output":
            channel_str = parts[-2]
            channel = int(channel_str)
            if _is_combo2() and not 5 <= channel <= 8:
                return
            state = bool(int(msg_str))
            if DEBUG:
                print(f"Received MQTT command for channel {channel}: {state}")
            if driver:
                changed = driver.set_output(channel, state)
                if changed and eeprom and getattr(driver, 'is_octal3', False):
                    write_octal3_output_state(eeprom, driver.octal3_states_bitmask())
            if mqtt:
                state_topic = f"{config_dict['MQTT_BASE_TOPIC']}/output/{channel}/state"
                mqtt.publish(state_topic, str(int(state)), retain=True)
    except (ValueError, IndexError, UnicodeError) as e:
        if DEBUG:
            print(f"Error parsing MQTT command: {e}")

def check_and_publish_inputs():
    """Publish configured direct inputs when one of their states changes."""
    global last_input_state
    input_channels = config_dict['DIGITAL_INPUT_CHANNELS']
    if not driver or not input_channels:
        return
    current_inputs = driver.read_all_inputs()
    if current_inputs is None:
        return
    if last_input_state is None or any(current_inputs[i] != last_input_state[i] for i in input_channels):
        if DEBUG:
            print("Input state changed, publishing updates")
        for i in input_channels:
            if current_inputs[i] is None:
                continue
            channel = i + 1
            state = current_inputs[i]
            topic = f"{config_dict['MQTT_BASE_TOPIC']}/input/{channel}"
            if mqtt:
                mqtt.publish(topic, str(int(state)), retain=True)
        last_input_state = current_inputs
        
def check_and_publish_analog():
    """Reads analog channels and publishes their values."""
    if not analog_driver or not mqtt:
        return
    try:
        results = analog_driver.read_all_analog_channels()
        if results:
            for channel, value in results.items():
                if value is not None:
                    # Get channel config to determine if it's voltage or current
                    channel_configs = analog_driver.channel_configs
                    if channel in channel_configs:
                        ch_config = channel_configs[channel]
                        # Try to get measurement_range, fallback to type if missing
                        if 'measurement_range' in ch_config:
                            range_code = int(ch_config['measurement_range'], 2)
                            config = analog_driver.range_configs.get(range_code)
                        else:
                            config = None
                        
                        # Determine unit based on type or config
                        if config and config['type'] == 'voltage':
                            unit = "V"
                        elif ch_config.get('type') == 'voltage':
                            unit = "V"
                        else:
                            unit = "mA"
                        
                        value_str = f"{value:.3f}"
                        if DEBUG:
                            print(f"Analog channel {channel}: {value_str}{unit}")
                        topic = f"{config_dict['MQTT_BASE_TOPIC']}/analog/{channel}"
                        mqtt.publish(topic, value_str, retain=True)
    except Exception as e:
        if DEBUG:
            print(f"Error reading/publishing analog values: {e}")

# Uncomment and comment above function if you wish to publish values only when they change
# def check_and_publish_analog():
#     """Reads analog channels and publishes their values only when they change."""
#     global last_analog_values
#     if not analog_driver or not mqtt:
#         return
#     try:
#         results = analog_driver.read_all_analog_channels()
#         if results:
#             for channel, value in results.items():
#                 if value is not None:
#                     # Get channel config to determine if it's voltage or current
#                     channel_configs = analog_driver.channel_configs
#                     if channel in channel_configs:
#                         ch_config = channel_configs[channel]
#                         # Try to get measurement_range, fallback to type if missing
#                         if 'measurement_range' in ch_config:
#                             range_code = int(ch_config['measurement_range'], 2)
#                             config = analog_driver.range_configs.get(range_code)
#                         else:
#                             config = None
#                         
#                         # Determine unit based on type or config
#                         if config and config['type'] == 'voltage':
#                             unit = "V"
#                         elif ch_config.get('type') == 'voltage':
#                             unit = "V"
#                         else:
#                             unit = "mA"
#                         
#                         # Check if value has changed from last published value
#                         last_value = last_analog_values.get(channel)
#                         if last_value != value:  # Only publish if value changed
#                             value_str = f"{value:.3f}"
#                             if DEBUG:
#                                 print(f"Analog channel {channel}: {value_str}{unit}")
#                             topic = f"{config_dict['MQTT_BASE_TOPIC']}/analog/{channel}"
#                             mqtt.publish(topic, value_str, retain=True)
#                             last_analog_values[channel] = value
#     except Exception as e:
#         if DEBUG:
#             print(f"Error reading/publishing analog values: {e}")

def check_and_publish_iso1211():
    """
    Advance the non-blocking ISO1211 sampled-mode scan by one step and publish
    a DI value when a channel measurement completes (round-robin, one FGND
    asserted at a time). Reuses the standard input topic structure.
    """
    if not iso1211_driver or not iso1211_driver.has_channels():
        return
    result = iso1211_driver.update()  # non-blocking; advances the state machine
    if result is None:
        return
    channel, value, changed = result
    if mqtt:
        topic = f"{config_dict['MQTT_BASE_TOPIC']}/input/{channel + 1}"
        mqtt.publish(topic, str(int(value)), retain=True)
        
# Uncomment and comment above if statement, if you wish to publish values only when they change
#     if changed and mqtt:
#         topic = f"{config_dict['MQTT_BASE_TOPIC']}/input/{channel}"
#         mqtt.publish(topic, str(int(value)), retain=True)
        
def _build_iso1211_channel_set(channels):
    result = set()
    for ch in channels:
        try:
            if int(ch.get('channel_type', -1)) == 3:  # ISO1211_CHANNEL_TYPE
                result.add(int(ch['channel_number']))
        except (TypeError, ValueError):
            continue
    return result

def read_eeprom_config():
    """Read configuration from EEPROM and return as dict."""
    global eeprom
    try:
        length_bytes = eeprom.read_bytes(0x000, 2)
        length = struct.unpack(">H", length_bytes)[0]
        if DEBUG:
            print("EEPROM data length:", length)
        if length > EEPROM_CONFIG_MAX_PACKED:
            if DEBUG:
                print("Error: Invalid data length in EEPROM")
            return None
        raw = eeprom.read_bytes(0x002, length)
        restored = unpack_config(raw)
        #print("Restored config from EEPROM:", ujson.dumps(restored))
        return restored
    except Exception as e:
        if DEBUG:
            print("Error reading/unpacking EEPROM:", e)
        return None

def main():
    global driver, mqtt, eeprom, buffer, analog_driver, iso1211_driver
    try:
        # Initialize I2C and EEPROM (EEPROM is optional — continue without it)
        i2c = _initialize_i2c()
        print("IoTflow script started")
        try:
            eeprom = EEPROM(i2c, EEPROM_ADDR)
        except RuntimeError as e:
            eeprom = None
            print(f"Warning: {e}")
            if not (_is_combo2() and config_dict['HARDWARE_MODE'] == 'gpio'):
                try:
                    print("I2C scan:", [hex(a) for a in i2c.scan()])
                except Exception:
                    pass
            print("Continuing without EEPROM (config.py defaults; latching-relay state will not persist)")

        # Read EEPROM configuration and update config_dict
        eeprom_config = read_eeprom_config() if eeprom else None
        if eeprom_config:
            if eeprom_config['mezzanine_type'].strip() == COMBO2:
                # Restore settings now; main initializes the drivers below.
                config_dict.update(_build_runtime_config(eeprom_config))
                i2c = _initialize_i2c()
            else:
                # Preserve existing boards' early initialization before Wi-Fi.
                update_config(eeprom_config)
            time.sleep(1)  # 1s delay for balance
            print("Loaded configuration from EEPROM")
        else:
            print("Failed to read EEPROM configuration, using config.py defaults")
            if _is_combo2():
                _validate_combo2(config_dict['HARDWARE'], config_dict['PIN_CONFIG'], config_dict['channels'])

        if not config_dict['WIFI_SSID']:
            print("No Wi-Fi SSID configured, skipping Wi-Fi connect")
        else:
            MqttManager.connect_wifi(config_dict['WIFI_SSID'], config_dict['WIFI_PASSWORD'])
        
        # print(config_dict)

        iso1211_channel_numbers = _build_iso1211_channel_set(config_dict.get('channels', []))

        # Initialize Wi-Fi, IotDriver, and MqttManager
        driver = IotDriver(**_build_iot_driver_kwargs(iso1211_channel_numbers))
        restore_octal3_output_states(publish=False)
        
        analog_driver = _initialize_analog_driver(i2c)
                         
        analog_driver.print_channel_configs()

        # Initialize ISO1211 sampled-mode DI driver.
        # SAFETY: its constructor de-asserts every fgnd_gpio (TLP188 OFF) as the
        # absolute first action before any other ISO1211 initialisation.
        iso1211_driver = Iso1211Driver(
            i2c,
            config_dict['I2C_DEVICE_ADDR'],
            config_dict['GPIO_HOST_PINS'],
            config_dict.get('channels', [])
        )
        iso1211_driver.print_channel_configs()

        mqtt = MqttManager(
            config_dict['MQTT_CLIENT_ID'],
            config_dict['MQTT_BROKER'],
            config_dict['MQTT_PORT'],
            command_callback=handle_mqtt_command
        )
                
        if mqtt.connect():
            command_topic = f"{config_dict['MQTT_BASE_TOPIC']}/output/+/set"
            mqtt.subscribe(command_topic)
            mqtt.publish(f"{config_dict['MQTT_BASE_TOPIC']}/status", "online", retain=True)
            restore_octal3_output_states(publish=True)
    
        last_status_update = time.time()
        poller = uselect.poll()
        poller.register(sys.stdin, uselect.POLLIN)
        
        wifi_retry_start = None   # timestamp of first retry attempt
        wifi_retry_stop = False   # flag to stop further retries

        while True:
            # Check for serial input
            events = poller.poll(0)  # You can place a timeout for responsiveness
            
            if events:  # Serial data is available
                # Keep processing serial input until buffer is empty
                while True:
                    events = poller.poll(0)
                    if not events:
                        # No more serial data - exit inner loop and go back to check again
                        break
                    
                    for _, flag in events:
                        if flag & uselect.POLLIN:
                            char = sys.stdin.read(1)
                            buffer += char
                            if START_MARKER in buffer and END_MARKER in buffer:
                                start = buffer.find(START_MARKER) + len(START_MARKER)
                                end = buffer.find(END_MARKER)
                                json_str = buffer[start:end]
                                buffer = buffer[end + len(END_MARKER):]
                                try:
                                    data = ujson.loads(json_str)
                                    if data.get("command") == "read":
                                        if DEBUG:
                                            print("Received read command")
                                        restored = read_eeprom_config()
                                        if restored:
                                            send_data_back(restored)
                                        else:
                                            send_data_back({"error": "Failed to read or unpack EEPROM data"})
                                    else:
                                        if data.get('mezzanine_type', '').strip() == COMBO2:
                                            _validate_combo2(data['hardware'], int(data['pin_config'], 2), data['channels'])
                                        packed = pack_config(data)
                                        if DEBUG:
                                            print("Packed size:", len(packed), "bytes")
                                        if len(packed) > EEPROM_CONFIG_MAX_PACKED:
                                            print("Error: Packed data too large for EEPROM")
                                            continue
                                        length_bytes = struct.pack(">H", len(packed))
                                        eeprom.write_bytes(0x000, length_bytes)
                                        eeprom.write_bytes(0x002, packed)
                                        if DEBUG:
                                            print("Wrote data to EEPROM")
                                        raw = eeprom.read_bytes(0x002, len(packed))
                                        restored = unpack_config(raw)
                                        if DEBUG:
                                            print("Restored config:", ujson.dumps(restored))
                                        send_data_back(restored)
                                        update_config(restored)
                                        if not config_dict['WIFI_SSID']:
                                            if DEBUG:
                                                print("No Wi-Fi SSID configured, skipping Wi-Fi connect")
                                        else:
                                            MqttManager.connect_wifi(config_dict['WIFI_SSID'],config_dict['WIFI_PASSWORD'])
                                except ValueError as e:
                                    if DEBUG:
                                        print("JSON parsing error:", e)
                                except OSError as e:
                                    if DEBUG:
                                        print("EEPROM operation error:", e)
                                except Exception as e:
                                    if DEBUG:
                                        print("Unexpected error:", e)
                
                # Finished processing all available USB serial input
                # Go back to the top of the loop to check for more USB serial data or do background tasks
                time.sleep(0.001)  # 1ms - let buffer refill
                continue

            # MQTT and I/O tasks
            if MqttManager.is_wifi_connected():
                wifi_retry_start = None
                wifi_retry_stop = False
                if mqtt:
                    try:
                        mqtt.check_for_messages()
                    except Exception as e:
                        if DEBUG:
                            print(f"Error checking MQTT messages: {e}")
                check_and_publish_inputs()
                check_and_publish_analog()
                check_and_publish_iso1211()
                if time.time() - last_status_update > config_dict['STATUS_UPDATE_INTERVAL_S']:
                    if mqtt:
                        mqtt.publish(f"{config_dict['MQTT_BASE_TOPIC']}/status", "online")
                    last_status_update = time.time()
            else:
                # --- Wi-Fi reconnect watchdog ---
                if not wifi_retry_stop:
                    if wifi_retry_start is None:
                        wifi_retry_start = time.time()
                        if DEBUG:
                            print("Wi-Fi lost, starting retry timer")

                    # Attempt reconnect only while <20 s from first retry
                    if time.time() - wifi_retry_start < 20:
                        if DEBUG:
                            print("Attempting Wi-Fi reconnect...")
                            
                        if not config_dict['WIFI_SSID']:
                            if DEBUG:
                                print("No Wi-Fi SSID configured, skipping Wi-Fi connect")
                        else:
                            MqttManager.connect_wifi(config_dict['WIFI_SSID'],config_dict['WIFI_PASSWORD'])
                        
                        if mqtt and mqtt.connect():
                            command_topic = f"{config_dict['MQTT_BASE_TOPIC']}/output/+/set"
                            mqtt.subscribe(command_topic)
                    else:
                        wifi_retry_stop = True
                        if DEBUG:
                            print("Wi-Fi reconnect timed out (30 s). Stopping retries.")

            time.sleep(0.01)  # 10ms delay for balance

    except Exception as e:
        print(f"A critical error occurred: {e}")
        print("Rebooting in 10 seconds...")
        time.sleep(10)
        machine.reset()

if __name__ == "__main__":
    main()
