# OzubaVCU

Vehicle control unit for driverless and teleoperated vehicles.

![Enclosure](hardware/enclosure/vcu_enclosure_iso.png)

## Features

- **MCU:** STM32F407VE, 168 MHz
- **Power:** 12/24 V battery input with protection; wake-up on ignition, CAN or RTC; always-on RTC/GNSS backup domain
- **Safety:** hardware watchdog relay that opens in under 100 ms if the firmware heartbeat stops
- **CAN:** 2 × CAN 2.0B (TJA1043), wake-up capable
- **Inputs:** 8 buffered analog inputs, 8 digital I/O (PWM, capture, encoder; 4 also analog)
- **Outputs:** 4 protected low-side drivers, 1 safety relay output
- **Navigation:** ASM330LHH 6-axis IMU + NEO-M9N GNSS, PPS-synchronised timebase
- **Radio:** RAK3172 LoRa for a remote dead-man switch and telemetry
- **Storage:** microSD (SDIO)
- **Interfaces:** USB-C, SWD (TC2030), 40-pin JAE MX23A harness connector
- **PCB:** 92.7 × 65.6 mm, 4 layers

Pinout and firmware notes: [hardware/OzubaVCU/PIN_ASSIGNMENT.md](hardware/OzubaVCU/PIN_ASSIGNMENT.md)

## Layout

- `hardware/OzubaVCU/`: KiCad project
- `hardware/enclosure/`: enclosure CAD and renders
- `hardware/simulation/`: RF trace simulation (openEMS)
