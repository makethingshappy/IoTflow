# 🌐 IoTflow  
**A Simple, Scalable Automation Engine**

[Official Website ](https://makethingshappy.io/pages/iotflow)

## 🌱 Make Things Happy Platform Philosophy
Modern prototyping tools make it easy to build a demo but extremely hard to transition that prototype into a stable, maintainable industrial product. Teams often redesign hardware from the ground up after using Raspberry Pi, Arduino, or similar prototyping boards, a costly and time-consuming process that burdens long-term support.

The **Make Things Happy** platform eliminates this gap by standardizing I/O hardware through the IoTextra module family and providing two clear integration paths:

**IoTbase** for full-featured, serial-ready solutions using SoMs, and **IoTsmart** for compact wireless MCU nodes. All modules are Open Hardware, well-documented, and usable independently.

To unify these hardware options on the software side, we created **IoTflow**, a lightweight orchestration layer that defines message topology, automation behavior, and Node-RED communication patterns. IoTflow enables predictable, scalable automation across diverse modules without requiring custom firmware for each device.

## 🧩 What Is IoTflow?

**IoTflow** is a lightweight workflow orchestration system designed to unify automation across **IoTextra Digital, Analog and Combo I/O modules** and **IoTsmart or IoTbase MCU nodes**.

It enables **no-code programming for distributed MCU nodes**, providing a consistent structure for MQTT-based communication and Node-RED automation.

IoTflow is not firmware itself, it is an orchestration layer that defines:

- Message topology  
- Workflow behavior  
- Automation patterns  
- Topic conventions  
- Node-RED flow organization  

This ensures reliable, scalable, and easily maintainable automation across multiple IoTextra, IoTsmart and IoTbase devices.

---

## 🛠️ Supported Hardware

### Microcontrollers and System On Modules (SoM)

* [**IoTbase PICO**](https://makethingshappy.io/products/iotbase-pico) - Compatible with Raspberry Pi Pico, Pico 2, Pico W, Pico 2W, Waveshare ESP32-S3 PICO
* [**IoTbase NANO**](https://makethingshappy.io/products/iotbase-nano) - Arduino Nano ESP32 or ESP32-S3 or Waveshare ESP32-S3 Nano
* **IoTbase Feather** - Coming Soon
* [**IoTsmart ESP32-S3**](https://makethingshappy.io/products/iotsmart-esp32-s3) - Tiny Adaptor Board with Cable is required for flashing
* [**IoTsmart RP2040**](https://makethingshappy.io/products/iotsmart-rp2040) or [**IoTsmart RP2350A**](https://makethingshappy.io/products/iotsmart-rp2350) - Tiny Adaptor Board with Cable is required for flashing
* [**IoTsmart XIAO**](https://makethingshappy.io/products/iotsmart-xiao) - Supports multiple Seeed XIAO-compatible SoMs — Coming Soon

*IoTsmart modules are System-on-Module (SOM) microcontroller boards that provide the primary compute and control functionality for the system.
Each module integrates a complete MCU environment, and different form factors (soldered SoM, slot-based modules such as the IoTsmart XIAO, etc.) are treated as implementation variations rather than separate device classes.*

<!-- CARRIER_COMPATIBILITY_START -->
# Carrier Board Software Compatibility

| Carrier Board | host-map | IoTflow (Node-RED) | MTH for Tasmota (formerly IoThome) | MTH for ESPHome |
|---|:---:|:---:|:---:|:---:|
| IoTbase PICO v.3.05 + RP2040 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/PICO/v.3.05/host-map.yaml) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoTflow/blob/main/Documentation/SETUP.md) | — | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTbase PICO v.3.05 + RP2350 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/PICO/v.3.05/host-map.yaml) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoTflow/blob/main/Documentation/SETUP.md) | — | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTbase PICO v.3.06 + Waveshare ESP32-S3-Pico | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/PICO/v.3.06/host-map.yaml) | 🔶 Coming Soon | 🔶 Coming Soon | 🔲 Planned |
| IoTbase PICO v.3.06 + Waveshare ESP32-C6-Pico | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/PICO/v.3.06/host-map.yaml) | 🔶 Coming Soon | 🔶 Coming Soon | 🔲 Planned |
| IoTbase PICO v.3.06 + RP2040 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/PICO/v.3.06/host-map.yaml) | 🔶 Coming Soon | — | 🔶 Coming Soon |
| IoTbase PICO v.3.06 + RP2350 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/PICO/v.3.06/host-map.yaml) | 🔶 Coming Soon | — | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTbase NANO v.3.06 + Waveshare ESP32-S3-NANO | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTbase/blob/main/NANO/v.3.06/host-map.yaml) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoTflow/blob/main/Documentation/SETUP.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoThome/blob/main/Documentation/Setup.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTbase Feather + Adafruit ESP32-C6 Feather | — | 🔶 Coming Soon | 🔶 Coming Soon | 🔲 Planned |
| IoTbase Feather + FeatherS3[D] ESP32-S3 | — | 🔲 Planned | 🔲 Planned | 🔲 Planned |
| IoTsmart RP2040 v.1.02 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/RP2040/v.1.02/host-map.yaml) | — | — | — |
| IoTsmart RP2350A v.1.02 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/RP2350A/v.1.02/host-map.yaml) | — | — | — |
| IoTsmart RP2350A v.2.02 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/RP2350A/v.2.02/host-map.yaml) | — | — | — |
| IoTsmart ESP32-S3 v.1.02 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/ESP32-S3/v.1.02/host-map.yaml) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoTflow/blob/main/Documentation/SETUP.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoThome/blob/main/Documentation/Setup.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTsmart ESP32-S3 v.2.01 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/ESP32-S3/v.2.01/host-map.yaml) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoTflow/blob/main/Documentation/SETUP.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoThome/blob/main/Documentation/Setup.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTsmart XIAO v.1.02 + XIAO RP2350 | — | — | — | — |
| IoTsmart XIAO v.1.02 + XIAO ESP32-S3 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/XIAO/v.1.02/host-map.yaml) | 🔶 Coming Soon | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoThome/blob/main/Documentation/Setup.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTsmart XIAO v.1.02 + XIAO ESP32-C5 | — | 🔲 Planned | 🔲 Planned | 🔲 Planned |
| IoTsmart XIAO v.1.02 + XIAO ESP32-C6 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/XIAO/v.1.02/host-map.yaml) | 🔲 Planned | 🔲 Planned | 🔲 Planned |
| IoTsmart XIAO v.2.01 + XIAO RP2350 | — | — | — | — |
| IoTsmart XIAO v.2.01 + XIAO ESP32-S3 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/XIAO/v.2.01/host-map.yaml) | 🔶 Coming Soon | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/IoThome/blob/main/Documentation/Setup.md) | [![Open](https://img.shields.io/badge/Open-green)](https://github.com/makethingshappy/MTH-for-ESPHome/blob/main/Documentation/Setup.md) |
| IoTsmart XIAO v.2.01 + XIAO ESP32-C5 | — | 🔲 Planned | 🔲 Planned | 🔲 Planned |
| IoTsmart XIAO v.2.01 + XIAO ESP32-C6 | [![yaml](https://img.shields.io/badge/yaml-blue)](https://github.com/makethingshappy/IoTsmart/blob/main/XIAO/v.2.01/host-map.yaml) | 🔲 Planned | 🔲 Planned | 🔲 Planned |

**Legend:**
- [![Open](https://img.shields.io/badge/Open-green)]() — available, click to open
- — — not applicable
- 🔶 — Coming Soon
- 🔲 — Planned

<!-- CARRIER_COMPATIBILITY_END -->

### Supported IoTextra Board Categories

**Digital I/O Boards**
* [**IoTextra Input**](https://makethingshappy.io/products/iotextra-input)
* **IoTextra Relay** — Planned
* [**IoTextra Relay2**](https://makethingshappy.io/products/iotextra-relay2)
* [**IoTextra SSR Small**](https://makethingshappy.io/products/iotextra-ssr-small)
* [**IoTextra MOSFET2**](https://makethingshappy.io/products/iotextra-mosfet2)
* **IoTextra Quadro** — Planned
* [**IoTextra Octal**](https://makethingshappy.io/products/iotextra-octal)
* [**IoTextra Octal2**](https://makethingshappy.io/products/iotextra-octal2)
* [**IoTextra Octal3**](https://makethingshappy.io/products/iotextra-octal3)
* [**IoTextra Octal4**](https://makethingshappy.io/products/iotextra-octal4)
* Custom digital mezzanines

**Analog I/O Boards**
* [**IoTextra Analog**](https://makethingshappy.io/products/iotextra-analog)
* **IoTextra Analog2** — Coming Soon
* [**IoTextra Analog3**](https://makethingshappy.io/products/iotextra-analog3)
* Custom analog mezzanines

**Combo I/O Boards**

* [**IoTextra Combo**](https://makethingshappy.io/products/iotextra-combo)
* **IoTextra Combo2** — Coming Soon
* Custom combo mezzanines

<!-- IOTEXTRA_NODERED_COMPATIBILITY_START -->
# IoTextra Node-RED Compatibility

| IoTextra Module | Node-RED | Blynk |
|---|:---:|:---:|
| Input | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/input_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/input_board_flow_with_blynk.json) |
| Relay | 🔶 Coming Soon | 🔶 Coming Soon |
| Relay2 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/relay2_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/relay2_board_flow_with_blynk.json) |
| SSR Small | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow_with_blynk.json) |
| MOSFET2 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow_with_blynk.json) |
| Quadro | 🔲 | 🔲 |
| Octal | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow_with_blynk.json) |
| Octal2 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow_with_blynk.json) |
| Octal3 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal3_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal3_board_flow_with_blynk.json) |
| Octal4 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow_with_blynk.json) |
| Analog | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_board_flow_with_blynk.json) |
| Analog2 | 🔲 | 🔲 |
| Analog3 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_3_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_3_board_flow_with_blynk.json) |
| Combo | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/combo_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/combo_board_flow_with_blynk.json) |
| Combo2 | 🔲 | 🔲 |

**Legend:**
- [![Example](https://img.shields.io/badge/Example-yellowgreen)]() — available, click to open
- 🔶 — Coming Soon
- 🔲 — Planned

<!-- IOTEXTRA_NODERED_COMPATIBILITY_END -->

<!-- IOTEXTRA_TASMOTA_COMPATIBILITY_START -->
# IoTextra Tasmota Compatibility
| IoTextra Module | IoTsmart ESP32-S3 | IoTsmart XIAO + XIAO ESP32-S3 | IoTbase PICO + Waveshare ESP32-S3-Pico | IoTbase NANO + Waveshare ESP32-S3-NANO | IoTbase Feather + Adafruit ESP32-C6 Feather |
|---|:---:|:---:|:---:|:---:|:---:|
| Input | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-input) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-input) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-input) | 🔶 |
| Relay | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-relay) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-relay) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-relay) | 🔲 |
| Relay2 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-relay2) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-relay2) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-relay2) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Feather.md#iotextra-relay2) |
| SSR Small | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-ssr-small) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-ssr-small) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-ssr-small) | 🔶 |
| MOSFET2 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-mosfet2) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-mosfet2) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-mosfet2) | 🔶 |
| Quadro | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-quadro) | 🔲 | 🔲 | 🔲 | 🔲 |
| Octal | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-octal) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-octal) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-octal) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Feather.md#iotextra-octal) |
| Octal2 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-octal2) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-octal2) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-octal2) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Feather.md#iotextra-octal2) |
| Octal3 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-octal3) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-octal3) | 🔲 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-octal3) | 🔲 |
| Octal4 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-octal4) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-octal4) | 🔲 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-octal4) | 🔲 |
| Analog | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-analog) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-analog) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-analog) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Feather.md#iotextra-analog) |
| Analog2 | 🔲 | 🔲 | 🔲 | 🔲 | 🔲 |
| Analog3 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-analog3) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-analog3) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-analog3) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Feather.md#iotextra-analog3) |
| Combo | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_ESP32-S3.md#iotextra-combo) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTsmart_XIAO_XIAO-ESP32-S3.md#iotextra-combo) | 🔶 | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Nano.md#iotextra-combo) | [![Template](https://img.shields.io/badge/Template-green)](https://github.com/makethingshappy/IoThome/blob/main/Tasmota_Templates/IoTbase_Feather.md#iotextra-combo) |
| Combo2 | 🔲 | 🔲 | 🔲 | 🔲 | 🔲 |

**Legend:**
- [![Template](https://img.shields.io/badge/Template-green)]() — available, click to open
- 🔶 — Coming Soon
- 🔲 — Planned

<!-- IOTEXTRA_TASMOTA_COMPATIBILITY_END -->

---

## 🚀 Supported IIoT Workflows

IoTflow is optimized for:

- MQTT-driven event automation  
- Multi-module digital, analog and combo I/O routing  
- Structured topic hierarchies for distributed MCU nodes  
- Node-RED automation flows (import-ready)  
- State-change event pipelines  
- Raspberry Pi, Linux gateways, and ESP32-S3 edge automation  
- Consistent MCU-to-gateway communication patterns  

These workflows allow developers to build stable systems without custom firmware logic for each device.

---

## 🧱 Node-RED Flow & Event-Driven Automation Structure

IoTflow provides import-ready Node-RED flows demonstrating how to implement reliable, event-driven automation across IoTextra and IoTsmart modules:

### The flows demonstrate:

- State-change detection and conditional logic
- Input → event → output control logic and mapping  
- MQTT communication handling and topic parsing
- Multi-device orchestration and routing patterns  
- Timed action automations, triggers, notifications and actuator chains
- Integration of IoTextra Digital, Analog and Combo modules with IoTsmart and IoTbase MCU nodes

### Event-Driven Automation Examples

Examples are stored inside the repository:

```
/Node-RED Examples/
```

These flows are compatible with any Node-RED environment and illustrate how to structure topics, triggers, and actions for predictable, scalable automation. Ideal for learning and rapid prototyping.

<!-- IOTEXTRA_NODERED_COMPATIBILITY_START -->
# IoTextra Node-RED Compatibility

| IoTextra Module | Node-RED | Blynk |
|---|:---:|:---:|
| Input | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/input_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/input_board_flow_with_blynk.json) |
| Relay | 🔶 Coming Soon | 🔶 Coming Soon |
| Relay2 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/relay2_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/relay2_board_flow_with_blynk.json) |
| SSR Small | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow_with_blynk.json) |
| MOSFET2 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/output_board_flow_with_blynk.json) |
| Quadro | 🔲 | 🔲 |
| Octal | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow_with_blynk.json) |
| Octal2 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow_with_blynk.json) |
| Octal3 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal3_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal3_board_flow_with_blynk.json) |
| Octal4 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/octal_board_flow_with_blynk.json) |
| Analog | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_board_flow_with_blynk.json) |
| Analog2 | 🔲 | 🔲 |
| Analog3 | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_3_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/analog_3_board_flow_with_blynk.json) |
| Combo | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/combo_board_flow.json) | [![Example](https://img.shields.io/badge/Example-yellowgreen)](https://github.com/makethingshappy/IoTflow/blob/main/Node-RED%20Examples/combo_board_flow_with_blynk.json) |
| Combo2 | 🔲 | 🔲 |

**Legend:**
- [![Example](https://img.shields.io/badge/Example-yellowgreen)]() — available, click to open
- 🔶 — Coming Soon
- 🔲 — Planned

<!-- IOTEXTRA_NODERED_COMPATIBILITY_END -->

---

## 🔗 MQTT Workflow Automation

MQTT is the core transport layer used by IoTflow.

### Features include:
- Well-defined, hierarchical MQTT topics  
- Event-driven reporting from IoTsmart and IoTbase nodes  
- Structured commands for digital, analog and combo I/O
- Consistent multi-module routing
- Compatibility with Mosquitto, EMQX, Aedes, and similar brokers  

This repository does **not** provide standalone MQTT client code, only the **automation structure** used to implement workflows.

---

## 📥 Installation & Quick Start

See full setup instructions in:

📄 **[`SETUP.md`](./Documentation/SETUP.md)**

### Quick Start

1. Clone or download this repository.  
2. Upload IoTflow Kernel MicroPython files to your MCU (via Thonny or any IDE).  
3. Use **IoTflow Forge** to configure workflow parameters and module definitions.  
4. Ensure an MQTT broker is active on your network.  
5. Install Node-RED on your gateway (Raspberry Pi or Linux host).  
6. Import flows from `/Node-RED Examples/`.  
7. Configure MQTT topics, device IDs, and automation logic.  
8. Deploy to activate automation.

IoTflow is intentionally lightweight and compatible with any MQTT + Node-RED stack.

---

## Demo Videos

- [▶️ IoTflow Hardware Demo](https://youtu.be/kompyhVLjO0)
- [▶️ IoTflow Workflow Demo](https://youtu.be/HO-ArWm3zr4)
- [▶️ IoTflow Workflow Demo - IoTextra Analog](https://youtu.be/bXxVSv7MvlY)
- [▶️ IoTflow Workflow Demo - IoTextra Analog 3](https://youtu.be/11e2om6UUQA)
- [▶️ IoTflow Workflow Demo - IoTextra Combo](https://youtu.be/hguTGqt5nd8)

---

## 📁 Folder Structure

```
IoTflow/
 ├─ Documentation/
 ├─ IoTflow Forge/
 ├─ IoTflow Kernel/
 ├─ Node-RED Examples/
 ├─ node-red-contrib-iotextra/
 └─ Media/
```

### Directory Overview

- **[`Documentation`](./Documentation/)** — Architecture notes, guides, and workflow documentation  
- **[`IoTflow Forge`](./IoTflow%20Forge/)** — Configuration generator for MCU nodes  
- **[`IoTflow Kernel`](./IoTflow%20Kernel/)** — Core MicroPython workflow engine  
- **[`Node-RED Examples`](./Node-RED%20Examples/)** — Node-RED automation flows  
- **[`node-red-contrib-iotextra`](./node-red-contrib-iotextra/)** — Node-RED IoTextra integration nodes  
- **[`Media`](./Media/)** — Images and example materials  

---

## 🔗 Reference Materials

### GPIO Examples for Device Integration

GPIO reference examples for IoTextra and IoTsmart will be added in future updates by the development team.  

These examples are not yet part of the hardware repositories.

### Pinout Diagrams (MCU Hosts)

Available inside each IoTsmart module folder:

- `RP2040/docs/`  
- `RP2350A/docs/`  
- `ESP32-S3/docs/`  

### SKU & Ordering Files

- **[IoTextra-Digital:](https://github.com/makethingshappy/IoTextra-Digital/tree/main)** `SKU Digital IoTextra.pdf`  
- **[IoTsmart:](https://github.com/makethingshappy/IoTsmart)** `SKU IoTsmart.pdf`

(Located in each repository root.)

### Node-RED Flow Library

- [node-red-contrib-iotextra on flows.nodered.org](https://flows.nodered.org/node/node-red-contrib-iotextra)

---

## 🔄 Planned Updates

Future additions may include:

- Extended automation templates  
- Expanded MQTT topic models  
- Enhanced IoTextra module integration  
- Secure MQTT authentication options  
- Additional distributed workflow examples  

All updates will follow the unified documentation and versioning model.

---

## 📜 Licensing

All IoTflow code, documentation, and media are licensed under:

📄 **[`LICENSE`](./LICENSE)**

Hardware licenses do not apply, this is a software-only repository.
