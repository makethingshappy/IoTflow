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
 IoTExtra Firmware Configuration
--------------------------------------------------------------
 This script defines all configuration parameters for Wi-Fi,
 MQTT, hardware selection, ADC ranges, and channel definitions
 used by the IoTextra Hardware Modules

 Author: Arshia Keshvari
 Role: Independent Developer, Engineer, and Project Author
 Last Updated: 2026-07-18
==============================================================
"""

# Mezzanine Type
MEZZANINE_TYPE = "IoTextra x"

# Wi-Fi Network Credentials
WIFI_SSID = ""
WIFI_PASSWORD = ""

# MQTT Broker Configuration
MQTT_BROKER = "x"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "pico-iotextra-controller-1" # Should be unique for each device

# MQTT Topic Structure
# The firmware will publish sensor states to "base_topic/input/N/state"
# and listen for commands on "base_topic/output/N/set".
MQTT_BASE_TOPIC = "iotextra/device_1"

# Hardware Mode
HARDWARE_MODE = "i2c" # either "i2c" or "gpio"

# Hardware Configuration
# I2C mode Configuration
# For IoTsmart ESP32-S3 v1.02 set SDA=16, SCL=15 here before reading EEPROM.
# GPIO11 is AP3 (mux A1) on that host, not SDA.
I2C_BUS_ID = 0     
I2C_SDA_PIN = 11 
I2C_SCL_PIN = 12
I2C_DEVICE_ADDR = 0x3f # The I2C address of the I/O Expander for IoTextra digital modules

# EEPROM Configuration
EEPROM_I2C_ADDR = 0x57  # EEPROM I2C address (different from IoTExtra module) can be 0x27
EEPROM_SIZE = 1024       # EEPROM size in bytes
EEPROM_CONFIG_ADDR = 0   # Starting address for configuration storage
# Last 16-byte page reserved for latching-relay ON/OFF state (Octal3 / Relay; not config).
# Config payload must not extend into this region.
EEPROM_OCTAL3_STATE_ADDR = 0x3F0
EEPROM_OCTAL3_STATE_SIZE = 16

# ADS1115 ADC Configuration
# | ADDR pin connected to | I²C address (7-bit) |
# | --------------------- | ------------------- |
# | GND                   | `0x48`              |
# | VDD                   | `0x49`              |
# | SDA                   | `0x4A`              |
# | SCL                   | `0x4B`              |

ADC_I2C_ADDRS = [0x49, 0x4B]  # use a list for multiple ADCs
ADC_SAMPLING_RATE = 128        # ADC SPS
ADC_TYPE = None                # Infer from MEZZANINE_TYPE
MUX_SETTLE_MS = 30
# Combo2: type 3, [0x68], 4 SPS (18 bit), PIN_CONFIG = 0x0F.
# IoTsmart ESP32-S3 v1.02: AP0..AP7 = 8, 9, 10, 11, 4, 5, 6, 7.
# HOST positions 3/4 (mux AP2/AP3) are GPIO 10/11.

# Voltage Ranges
# | Binary Code  | Range   | Polarity |
# | ------------ | ------- | -------- |
# | `0b00000001` | 0–0.5 V | Unipolar |
# | `0b00000010` | 0–5 V   | Unipolar |
# | `0b00000011` | 0–10 V  | Unipolar |
# | `0b10000001` | ±0.5 V  | Bipolar  |
# | `0b10000010` | ±5 V    | Bipolar  |
# | `0b10000011` | ±10 V   | Bipolar  |
# 
# Current Ranges
# | Binary Code  | Range   | Polarity |
# | ------------ | ------- | -------- |
# | `0b00100001` | 0–20 mA | Unipolar |
# | `0b10100001` | ±20 mA  | Bipolar  |
# | `0b00100010` | 4–20 mA | Unipolar |
# | `0b00100011` | 0–40 mA | Unipolar |

# Quick Reference
# Bit 5: 0 = Voltage, 1 = Current
# Bit 7: 0 = Unipolar, 1 = Bipolar
# Bits 0–1: Range selection

# ADS1115 ADC Voltage / Current Measurement Range
# EXAMPLE: ADC_MEASUREMENT_RANGE = 0b10000011

# GPIO mode Configuration
# Layout for GPIO pins on a HOST connector
# channel_number: gpio_pin
GPIO_HOST_PINS = {
    1: 10, # AP0
    2: 11, # AP1
    3: 12, # AP2
    4: 13, # AP3
    5: 14, # AP4
    6: 15, # AP5
    7: 18, # AP6
    8: 19, # AP7
}

# Pin Configuration of the board: 1 -> input channel, 0 -> output channel
# The channels are in this order 0b[P7][P6][P5][P4][P3][P2][P1][P0]
# You can find the pin configuration of the module on the schematic of the IoTExtra board
# IoTExtra Relay2 -> 0b11110000 ATTENTION: check the schematic (P4-P7 i.e. channels 5-8 are unused)
# IoTExtra Relay -> 0b00000000 (CH1-4 GPIO SPST outputs, CH5-8 latching I2C outputs)
# IoTExtra Input -> 0b11111111
# IoTExtra Octal / Octal2 / Octal4 -> 0b00001111 (P0-P3 inputs, P4-P7 outputs)
# IoTExtra Combo -> 0b11000000
# IoTExtra Analog -> 0b00000000
# IoTextra Quadro -> 0b11001111
PIN_CONFIG = 0b11001111


STATUS_UPDATE_INTERVAL_S = 30 # How often to publish status updates (in seconds)


# --- ISO1211 sampled-mode digital input channels (IoTextra Quadro) ---
# Sampled-mode channels (90V DC, 110V AC, 220V AC; JM jumper OPEN) are handled
# by iso1211_driver.py, NOT by the standard DI driver. Direct-mode
# channels (12-60V DC, JM closed) stay on the existing DI driver unchanged.
# IoTextra Octal4 ISO1211 inputs are direct-mode (channel_type "1") — there is
# no MCU-driven FGND/TLP188 pin, so do not use channel_type "3" on Octal4.
#
# A sampled-mode channel uses channel_type "3" and these fields:
#   "channel_type":   "3"            -> ISO1211 sampled-mode DI
#   "interface_type": "01" or "11"   -> OUT read source (same as standard DI):
#                                       "01" = direct MCU GPIO pin (out_source "gpio")
#                                       "11" = TCA9534 I2C expander  (out_source "i2c")
#   "channel_number": 0-7            -> OUT position (TCA9534 bit / HOST-pin lookup) + MQTT topic
#   "actions":        0              -> read-only
#   "fgnd_gpio":      <pin number>   -> HOST pin driving TLP188/FGND. REQUIRED and
#                                       UNIQUE to sampled mode. Invalid/missing -> channel skipped.
#   "out_gpio":       <pin number>   -> OPTIONAL, only for interface_type "01". Explicit OUT pin;
#                                       defaults to GPIO_HOST_PINS[channel_number + 1] if omitted.
#
# Example (uncomment / load via EEPROM to use on a Quadro module):
# CHANNELS = [
#     {"name": "IN1", 
#      "channel_type": "3", 
#      "interface_type": "11",
#      "channel_number": 0, 
#      "actions": 0, 
#      "fgnd_gpio": 17
#      # OUT via TCA9534 bit 0
#     },
#     {"name": "IN2", 
#      "channel_type": "3", 
#      "interface_type": "01",
#      "channel_number": 1, 
#      "actions": 0, 
#      "fgnd_gpio": 18, 
#      "out_gpio": 10   # OUT via GPIO 10
#     },
# ]

CHANNELS = [
    {
      "name": "Sensor A",
      "channel_type": "2",
      "interface_type": "01",
      "channel_number": 0,
      "actions": 0,
      "measurement_range": "0b10000011",
      "adc_hardware_gain": 0.23761904761904762,
      "shunt_resistance": 0.249,
      "adc_offset": 0.0
    },
    {
      "name": "Sensor B",
      "channel_type": "2",
      "interface_type": "01",
      "channel_number": 1,
      "actions": 0,
      "measurement_range": "0b10100001",
      "adc_hardware_gain": 0.23761904761904762,
      "shunt_resistance": 0.249,
      "adc_offset": 0.0
    },
    {
      "name": "Sensor C",
      "channel_type": "2",
      "interface_type": "01",
      "channel_number": 2,
      "actions": 0,
      "measurement_range": "0b10000011",
      "adc_hardware_gain": 0.23761904761904762,
      "shunt_resistance": 0.249,
      "adc_offset": 0.0
    },
    {
      "name": "Sensor D",
      "channel_type": "2",
      "interface_type": "01",
      "channel_number": 3,
      "actions": 0,
      "measurement_range": "0b10100001",
      "adc_hardware_gain": 0.23761904761904762,
      "shunt_resistance": 0.249,
      "adc_offset": 0.0
    }

]



