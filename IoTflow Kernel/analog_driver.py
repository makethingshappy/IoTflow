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
================================================================================
IoTextra Analog Driver Module
================================================================================

Author: Arshia Keshvari
Last Updated: 2026/05/04

Description:
This module provides a unified driver for managing multiple external ADCs
(ADS1115, ADS7828 and MCP3421) for analog input acquisition in embedded systems.

It abstracts raw ADC sampling into calibrated engineering measurements,
supporting both voltage and current sensing through configurable hardware
front-ends (gain stages, shunt resistors, and offset correction).

It handles configuration based on measurement ranges, hardware gains,
and shunt resistances from JSON configuration.

The driver supports three hardware modes:

1. ADS1115 Mode (Differential Input ADC)
   - 16-bit precision ADC over I2C
   - Differential measurement pairs (A0–A1, A2–A3, etc.)
   - Programmable gain amplifier (PGA)
   - Used for higher accuracy voltage/current measurements
   - Supports bipolar and unipolar input ranges

2. ADS7828 Mode (Single-Ended Input ADC)
   - 12-bit precision ADC with internal 2.5V reference
   - 8 single-ended channels (CH0–CH7)
   - Fixed reference scaling (no programmable gain)
   - Used for simpler multi-channel voltage / current measurements

3. Combo2 (MCP3421 + TMUX4052)
   - Poll read_all_analog_channels() until a complete sweep is available.
   - The scanner exclusively owns the mux and the one-shot ADC.

Key Features:
- Multi-ADC support (multiple devices per I2C bus)
- Per-channel configuration from JSON
- Automatic gain selection (ADS1115)
- Hardware scaling (op-amp / front-end correction factor)
- Current measurement via shunt resistor conversion
- Safe clamping to configured engineering ranges
- Voltage measurements (0-0.5V, 0-5V, 0-10V, ±0.5V, ±5V, ±10V)
- Current measurements (0-20mA, 4-20mA, ±20mA, 0-40mA)
- Unified interface across ADS1115 and ADS7828

Dependencies:
- ads1x15.py (ADS1115 driver) library for ADS1115 communication
- ads7828.py (ADS7828 driver)
- MicroPython machine.I2C
- time
================================================================================
"""

from machine import Pin
from config_serializer import DEFAULT_MUX_SETTLE_MS, resolve_adc_type
import ads1x15
import ads7828
import time

class AnalogDriver:
    def __init__(self, i2c, config):
        """
        Initialize the Analog Driver with configuration from JSON.
        
        Args:
            i2c: Initialized I2C bus object
            config: Configuration dictionary containing:
                - adc_i2c_addrs: List of ADC I2C addresses (hex strings)
                - adc_sampling_rate: Sampling rate in SPS
                - channels: List of channel configurations with analog settings
        """
        self.i2c = i2c
        self.config = config
        self.adcs = []
        self.channel_configs = {}

        mezzanine_type = (self.config.get('mezzanine_type') or '').strip()
        hardware = config.get('hardware', {})
        self.adc_type = resolve_adc_type(mezzanine_type, hardware.get('adc_type'))
        self._use_ads7828 = self.adc_type == 5
        
        # Rate mapping (SPS to rate index for ADS1x15 driver)
        self.rate_map = {
            8: 0,    # 128/8 SPS for ADS1115/ADS1015
            16: 1,   # 250/16 SPS
            32: 2,   # 490/32 SPS
            64: 3,   # 920/64 SPS
            128: 4,  # 1600/128 SPS (default)
            250: 5,  # 2400/250 SPS
            475: 6,  # 3300/475 SPS
            860: 7   # -/860 SPS
        }
        
        # ADS1115 gain settings and their corresponding full-scale ranges
        self.ads_gains = {
            0: (6.144, 0),   # ±6.144V, 2/3x gain
            1: (4.096, 1),   # ±4.096V, 1x gain
            2: (2.048, 2),   # ±2.048V, 2x gain
            3: (1.024, 3),   # ±1.024V, 4x gain
            4: (0.512, 4),   # ±0.512V, 8x gain
            5: (0.256, 5)    # ±0.256V, 16x gain
        }
        
        # Measurement range lookup table
        # Binary format: 0bPCRR (P=Polarity, C=Current, RR=Range)
        self.range_configs = {
            # Voltage ranges (bit 5 = 0)
            0b00000001: {'type': 'voltage', 'min': 0, 'max': 0.5, 'bipolar': False, 'ads_gain': 4},
            0b00000010: {'type': 'voltage', 'min': 0, 'max': 5.0, 'bipolar': False, 'ads_gain': 1},
            0b00000011: {'type': 'voltage', 'min': 0, 'max': 10.0, 'bipolar': False, 'ads_gain': 0},
            0b10000001: {'type': 'voltage', 'min': -0.5, 'max': 0.5, 'bipolar': True, 'ads_gain': 4},
            0b10000010: {'type': 'voltage', 'min': -5.0, 'max': 5.0, 'bipolar': True, 'ads_gain': 1},
            0b10000011: {'type': 'voltage', 'min': -10.0, 'max': 10.0, 'bipolar': True, 'ads_gain': 0},
            # Current ranges (bit 5 = 1)
            0b00100001: {'type': 'current', 'min': 0, 'max': 20, 'bipolar': False, 'ads_gain': 1},
            0b10100001: {'type': 'current', 'min': -20, 'max': 20, 'bipolar': True, 'ads_gain': 1},
            0b00100010: {'type': 'current', 'min': 4, 'max': 20, 'bipolar': False, 'ads_gain': 1},
            0b00100011: {'type': 'current', 'min': 0, 'max': 40, 'bipolar': False, 'ads_gain': 0}
        }
        
        self._parse_channel_configs()
        self._initialize_adcs()
    
    def _initialize_adcs(self):
        """Initialize all ADCs from the configuration."""
        adc_addrs = self.config.get('hardware', {}).get('adc_i2c_addrs', [])
        if self.adc_type == 3:
            from mcp3421 import MCP3421
            hw = self.config['hardware']
            if len(adc_addrs) != 1:
                raise ValueError("Combo2 requires one MCP3421")
            addr = int(adc_addrs[0], 16)
            adc = MCP3421(self.i2c, addr, hw.get('adc_sampling_rate', 4))
            self.adcs.append({'address': addr, 'instance': adc})
            self._settle_ms = hw.get('mux_settle_ms', DEFAULT_MUX_SETTLE_MS)
            if type(self._settle_ms) is not int or not 0 <= self._settle_ms <= 65535:
                raise ValueError("Invalid Combo2 mux settling time")
            pins = hw['gpio_host_pins']
            a0 = pins.get(3, pins.get('3'))
            a1 = pins.get(4, pins.get('4'))
            if a0 is None or a1 is None or int(a0) == int(a1):
                raise ValueError("Combo2 needs distinct AP2/AP3 GPIOs")
            self._a0 = Pin(int(a0), Pin.OUT)
            self._a1 = Pin(int(a1), Pin.OUT)
            self._scan_channels = sorted(self.channel_configs)
            self._scan_index = 0
            self._results = {}
            self._selected_at = self._started_at = None
            return
        
        for addr_str in adc_addrs:
            try:
                addr = int(addr_str, 16)
                if self._use_ads7828:
                    adc = ads7828.ADS7828(self.i2c, addr)
                    self.adcs.append({'address': addr, 'instance': adc})
                    print(f"Initialized ADS7828 at address {addr_str}")
                else:
                    # Initialize with default gain=1, will be set per channel read
                    adc = ads1x15.ADS1115(self.i2c, addr, gain=1)
                    self.adcs.append({'address': addr, 'instance': adc})
                    print(f"Initialized ADS1115 at address {addr_str}")
            except Exception as e:
                print(f"Error initializing ADC at {addr_str}: {e}")
    
    def _parse_channel_configs(self):
        """Parse channel configurations for analog channels."""
        channels = self.config.get('channels', [])
        
        for channel in channels:
            # Check if this is an analog input channel (channel_type == 2)
            if int(channel.get('channel_type')) == 2:
                ch_num = channel.get('channel_number')
                
                # Parse measurement range (binary string or integer)
                range_code = channel.get('measurement_range', '0b00000010')
                if isinstance(range_code, str):
                    range_code = int(range_code, 2)
                
                # Get range configuration
                range_config = self.range_configs.get(range_code, None)
                if self.adc_type == 3:
                    if ch_num not in range(4) or ch_num in self.channel_configs:
                        raise ValueError("Invalid or duplicate Combo2 mux input")
                    if not range_config or range_config['bipolar']:
                        raise ValueError("Combo2 requires a unipolar range")
                if range_config is None:
                    print(f"Warning: Unknown measurement range {bin(range_code)} for channel {ch_num}")
                    continue
                
                # Build channel configuration
                self.channel_configs[ch_num] = {
                    'name': channel.get('name', f'Channel {ch_num}'),
                    'measurement_range': bin(range_code),  # Store as binary string for compatibility
                    'type': range_config['type'],
                    'min': range_config['min'],
                    'max': range_config['max'],
                    'bipolar': range_config['bipolar'],
                    'ads_gain': range_config['ads_gain'],
                    'hardware_gain': channel.get('adc_hardware_gain', 0.2048 if self.adc_type == 3 else 0.23761904761904762),
                    'shunt_resistance': channel.get('shunt_resistance', 0.249),
                    'offset': channel.get('adc_offset', 0.0),
                    'range_code': range_code
                }
                if self.adc_type == 3:
                    self.channel_configs[ch_num]['pga'] = 8 if range_code == 1 else 1
                
                print(f"Configured channel {ch_num}: {self.channel_configs[ch_num]['name']}, "
                      f"type={range_config['type']}, range={range_config['min']} to {range_config['max']}")
    
    def _get_adc_for_channel(self, channel_number):
        """
        Determine which ADC handles a given channel.
        
        ADS1115 mapping (differential pairs):
        - Channel 0-1: ADC 0 (A0-A1, A2-A3)
        - Channel 2-3: ADC 1 (A0-A1, A2-A3)
        - Channel 4-5: ADC 2 (A0-A1, A2-A3)
        - Channel 6-7: ADC 3 (A0-A1, A2-A3)

        ADS7828 mapping (single-ended):
        - Channel 0-7: ADC 0 (CH0..CH7)
        
        Returns:
            tuple: (adc_instance, channel_spec)
              - ADS1115: channel_spec is (ch1, ch2) differential pair
              - ADS7828: channel_spec is (ch, None) single-ended channel
        """
        if self.adc_type == 3:
            # The synchronous read helpers must not interrupt a pending sweep.
            return None, None
        if self._use_ads7828:
            adc_index = channel_number // 8
            ch = channel_number % 8
            if adc_index >= len(self.adcs):
                return None, None
            adc = self.adcs[adc_index]['instance']
            return adc, (ch, None)

        adc_index = channel_number // 2
        pair_index = channel_number % 2

        if adc_index >= len(self.adcs):
            return None, None

        adc = self.adcs[adc_index]['instance']

        # Map to differential pairs: 0 -> (0,1), 1 -> (2,3)
        if pair_index == 0:
            return adc, (0, 1)
        else:
            return adc, (2, 3)
    
    def read_channel_raw(self, channel_number):
        """
        Read raw ADC value from specified channel.
        
        Args:
            channel_number: Channel number (global index based on ADC configuration)
            
        Returns:
            int: Raw ADC value, or None on error
        """
        adc, channels = self._get_adc_for_channel(channel_number)

        if adc is None:
            print(f"Error: No ADC configured for channel {channel_number}")
            return None

        try:
            # ADS7828 (single-ended)
            if self._use_ads7828:
                return adc.read_channel(channels[0])

            # ADS1115: apply per-channel gain before reading (shared ADC)
            ch_cfg = self.channel_configs.get(channel_number)
            if ch_cfg is not None:
                adc.gain = ch_cfg.get('ads_gain', adc.gain)

            # Get sampling rate
            sampling_rate = self.config.get('hardware', {}).get('adc_sampling_rate', 128)
            rate_idx = self.rate_map.get(sampling_rate, 4)  # Default to 128 SPS

            # Perform differential read
            return adc.read(
                rate=rate_idx,
                channel1=channels[0],
                channel2=channels[1]
            )

        except Exception as e:
            print(f"Error reading channel {channel_number}: {e}")
            return None
    
    def read_channel_voltage(self, channel_number):
        """
        Read voltage from specified channel (ADC voltage, before hardware scaling).
        
        Args:
            channel_number: Channel number
            
        Returns:
            float: Voltage in volts, or None on error
        """
        raw_value = self.read_channel_raw(channel_number)
        if raw_value is None:
            return None
        
        adc, _ = self._get_adc_for_channel(channel_number)
        if adc is None:
            return None
        
        voltage = adc.raw_to_v(raw_value)
        return voltage
    
    def read_channel_physical(self, channel_number):
        """
        Read physical value (voltage or current) from specified channel.
        Applies hardware gain, shunt resistance, and offset corrections.
        
        Args:
            channel_number: Channel number
            
        Returns:
            float: Physical value (V or mA), or None on error
        """
        if channel_number not in self.channel_configs:
            print(f"Error: Channel {channel_number} not configured")
            return None
        
        config = self.channel_configs[channel_number]
        
        # Read ADC voltage
        adc_voltage = self.read_channel_voltage(channel_number)
        if adc_voltage is None:
            return None
        
        return self._physical_value(config, adc_voltage)

    @staticmethod
    def _physical_value(config, adc_voltage):
        # Apply hardware gain (divide by K to get actual voltage)
        scaled_voltage = adc_voltage / config['hardware_gain']
        
        # Convert based on measurement type
        if config['type'] == 'voltage':
            physical_value = scaled_voltage
        else:  # current
            # V / kOhm gives mA (Combo2: 249 ohms = 0.249 kOhm).
            physical_value = (scaled_voltage / config['shunt_resistance'])
        
        # Apply offset
        physical_value += config['offset']
        
        # Clamp to range
        physical_value = max(config['min'], min(config['max'], physical_value))
        
        return physical_value

    def _poll_combo2(self, trace=None):
        """Advance one mux/ADC transaction without sleeping or changing input mid-shot."""
        if not self._scan_channels:
            return {}
        channel = self._scan_channels[self._scan_index]
        config = self.channel_configs[channel]
        adc = self.adcs[0]['instance']
        try:
            if self._selected_at is None:
                # HOST AP2/AP3 are raw levels, not active-low relay commands.
                self._a0.value(channel & 1)
                self._a1.value((channel >> 1) & 1)
                self._selected_at = time.ticks_ms()
                return None

            now = time.ticks_ms()
            if self._started_at is None:
                if time.ticks_diff(now, self._selected_at) < self._settle_ms:
                    return None
                adc.start(config['pga'])
                self._started_at = time.ticks_ms()
                return None

            elapsed = time.ticks_diff(now, self._started_at)
            if elapsed < adc.first_poll_ms:
                return None
            if elapsed > adc.timeout_ms:
                raise OSError("MCP3421 conversion timed out")
            code = adc.read_ready()
            if code is None:
                return None
            adc_voltage = adc.raw_to_v(code)
            value = self._physical_value(config, adc_voltage)
        except OSError as exc:
            print("Combo2 input {}: {}".format(channel, exc))
            value = None
        else:
            if trace is not None:
                trace(channel, adc.last_frame, code, adc_voltage, elapsed)

        self._results[channel] = value
        self._selected_at = self._started_at = None
        self._scan_index += 1
        if self._scan_index == len(self._scan_channels):
            self._scan_index = 0
            results = self._results
            self._results = {}
            return results
        return None
    
    def read_all_analog_channels(self, trace=None):
        """
        Read all configured analog channels.
        
        Optional Combo2 bench callback: trace(channel, frame, code, adc_voltage, elapsed_ms).

        Returns:
            dict: channel_number -> physical_value, or None during a Combo2 sweep.
        """
        if self.adc_type == 3:
            return self._poll_combo2(trace)
        results = {}
        for ch_num in self.channel_configs.keys():
            value = self.read_channel_physical(ch_num)
            results[ch_num] = value
        return results
    
    def set_channel_gain(self, channel_number, gain_index):
        """
        Set the ADS1115 gain for a specific channel's ADC.
        Note: This reinitializes the ADC instance with the new gain.
        
        Args:
            channel_number: Channel number
            gain_index: Gain index (0-5)
        """
        if self.adc_type == 3:
            raise ValueError("Combo2 PGA is determined by the measurement range")
        if self._use_ads7828:
            print("Warning: ADS7828 does not support programmable gain")
            return

        adc_index = channel_number // 2
        if adc_index >= len(self.adcs):
            print(f"Error: No ADC for channel {channel_number}")
            return
        
        addr = self.adcs[adc_index]['address']
        try:
            # Reinitialize ADC with new gain
            new_adc = ads1x15.ADS1115(self.i2c, addr, gain=gain_index)
            self.adcs[adc_index]['instance'] = new_adc
            print(f"Set gain {gain_index} for ADC at 0x{addr:02X}")
        except Exception as e:
            print(f"Error setting gain: {e}")
    
    def get_channel_info(self, channel_number):
        """
        Get configuration information for a channel.
        
        Args:
            channel_number: Channel number
            
        Returns:
            dict: Channel configuration, or None if not found
        """
        return self.channel_configs.get(channel_number, None)
    
    def print_channel_configs(self):
        """Print all configured analog channels."""
        print("\n=== Analog Channel Configuration ===")
        for ch_num, config in self.channel_configs.items():
            print(f"Channel {ch_num}: {config['name']}")
            print(f"  Type: {config['type']}")
            print(f"  Range: {config['min']} to {config['max']}")
            print(f"  Bipolar: {config['bipolar']}")
            if self.adc_type == 3:
                print(f"  MCP3421 PGA: x{config['pga']}")
            else:
                print(f"  ADS Gain: {config['ads_gain']} (±{self.ads_gains[config['ads_gain']][0]}V)")
            print(f"  Hardware Gain (K): {config['hardware_gain']}")
            if config['type'] == 'current':
                print(f"  Shunt Resistance: {config['shunt_resistance']} Ω")
            print(f"  Offset: {config['offset']}")
            print()
