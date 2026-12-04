# euskoelECU — MCU pin assignment and connector pinout

**MCU:** STM32G474VETx (LQFP100), U2 · **Harness connector:** JAE MX23A40NF1 (40 pins), U1
**Sources:** STM32G474xB/xC/xE datasheet DS12288 Rev 6 (Table 12 pin definitions, Table 13 alternate functions) and the current KiCad netlist.
**Status:** proposal. None of this is wired in the schematic yet; signals marked *new* need circuitry that doesn't exist yet (see §8).

---

## 1. Design rules used

1. **One peripheral instance per subsystem.** No bus or timer is shared between unrelated functions. The only shared bus is SPI3, used by the IMU and magnetometer, which belong to the same subsystem.
2. **Analog stays analog.** The eight sensor inputs are on pins 15–22 and 28. Their package neighbours are other analog inputs or static/unused pins: no PWM, clock or UART edges next to an ADC pin. Fast-switching signals (PWM, SPI, UART, CAN) are on non-analog pins wherever possible.
3. **Sensor ADCs are separate from monitoring ADCs.** ADC1/ADC2 sample only the external sensors (dual simultaneous mode is possible: APPS1 and APPS2 at the same instant). ADC3/4/5 sample supply and diagnostic voltages, so housekeeping never delays a pedal sample.
4. **The digital inputs are as versatile as possible.** Each of IO1–IO8 is on a timer input-capture channel: TIM2 (32-bit) for IO1–4, TIM4 for IO5–8. So each one can measure frequency, period or duty (wheel speed, flow meter, PWM sensor) as well as act as an interrupt. Every IO has its own EXTI line. IO4–IO7 can also be read by an ADC.
5. **The outputs are safe in hardware.** L1–L4 are on an advanced timer (TIM20) whose **break input is driven by the watchdog output**. If the watchdog trips, the timer forces all four gates off in hardware, with no firmware involved.
6. **Reset-time behaviour is checked.** No CAN TX pin can be pulled dominant during reset. The heartbeat pin can't produce a spurious edge at boot. The USB-PD dead-battery pull-downs (PB4/PB6) only land on LED pins.
7. **5 V tolerance.** All external signals reach the MCU through dividers, clamps or op-amps that run from 3.3 V. Some sensor and IO pins are `TT` (3.6 V tolerant, not 5 V tolerant); that's acceptable because of the BAV99 clamps and 3.3 V op-amp outputs, but **don't remove those protections**.

---

## 2. Pin allocation by subsystem

Pin = LQFP100 pin number. "Schematic net" is the existing net name; `*new*` means the net or circuit still has to be added.

### System, debug, clocks

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 12 | PF0 | HSE_IN | OSC_IN | `/MCU/HSE_IN` |  |
| 13 | PF1 | HSE_OUT | OSC_OUT | `/MCU/HSE_OUT` |  |
| 76 | PA13 | SWDIO | SWDIO | `/MCU/SWGPIO` |  |
| 77 | PA14 | SWCLK | SWCLK | `/MCU/SWCLK` |  |
| 90 | PB3 | SWO | TRACESWO | `/MCU/SWO` |  |
| 95 | PB8 | BOOT0 | BOOT0 | `/MCU/BOOT0` | PB8-BOOT0 pin |

### USB

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 7 | PC13 | VBUS_PRESENT | GPIO | `/USB/VBUS_PRESENT` | input, polled (EXTI13 shared with IO6) |
| 72 | PA11 | USB_DM | USB_DM | `/USB/D-` |  |
| 73 | PA12 | USB_DP | USB_DP | `/USB/D+` |  |

### CAN

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 43 | PE12 | CAN_SILENT | GPIO | `*new* (U12/U14/U16 pin 8)` | shared TJA1051 S (all 3) |
| 52 | PB13 | CAN2_TX | FDCAN2_TX | `/CAN2/CAN_TX` |  |
| 69 | PA8 | CAN3_RX | FDCAN3_RX | `/CAN3/CAN_RX` |  |
| 78 | PA15 | CAN3_TX | FDCAN3_TX | `/CAN3/CAN_TX` |  |
| 82 | PD0 | CAN1_RX | FDCAN1_RX | `/CAN1/CAN_RX` |  |
| 83 | PD1 | CAN1_TX | FDCAN1_TX | `/CAN1/CAN_TX` |  |
| 92 | PB5 | CAN2_RX | FDCAN2_RX | `/CAN2/CAN_RX` |  |

### INS (IMU + magnetometer + GNSS)

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 5 | PE6 | MAG_DRDY | GPIO | `*new* (magnetometer)` | EXTI6 |
| 32 | PB0 | GPS_EXTINT | GPIO | `/INS/GPS_EXTINT` |  |
| 34 | PB2 | GPS_RESET_N | GPIO | `*new* (U5 RESET_N)` | open-drain |
| 51 | PB12 | IMU_CS | GPIO | `/INS/CS` |  |
| 54 | PB15 | MAG_CS | GPIO | `*new* (magnetometer)` |  |
| 70 | PA9 | GPS_RXD (MCU TX) | USART1_TX | `/INS/RX` |  |
| 71 | PA10 | GPS_TXD (MCU RX) | USART1_RX | `/INS/TX` |  |
| 79 | PC10 | INS_SCK | SPI3_SCK | `/INS/SCK` |  |
| 80 | PC11 | INS_MISO | SPI3_MISO | `/INS/MISO` |  |
| 81 | PC12 | INS_MOSI | SPI3_MOSI | `/INS/MOSI` |  |
| 84 | PD2 | IMU_INT2 | GPIO | `*new* (U4 INT2)` | EXTI2 |
| 96 | PB9 | GPS_TPS | TIM17_CH1 | `/INS/GPS_TPS` | input capture |
| 97 | PE0 | IMU_INT1 | GPIO | `/INS/IMU_INT` | EXTI0 |

### Radio links

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 29 | PA7 | RADIO_NRST | GPIO | `/RADIO/RST` | open-drain |
| 55 | PD8 | ELRS_RX (MCU TX) | USART3_TX | `*new* (ELRS header)` |  |
| 56 | PD9 | ELRS_TX (MCU RX) | USART3_RX | `*new* (ELRS header)` |  |
| 87 | PD5 | RAK_RX (MCU TX) | USART2_TX | `/RADIO/RX` |  |
| 88 | PD6 | RAK_TX (MCU RX) | USART2_RX | `/RADIO/TX` |  |

### I²C

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 65 | PC6 | I2C_SCL | I2C4_SCL | `/EEPROM/SCL` |  |
| 66 | PC7 | I2C_SDA | I2C4_SDA | `/EEPROM/SDA` |  |

### Analog sensor inputs (ADC1/ADC2)

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 15 | PC0 | A3 | ADC12_IN6 | `/IO/A3` |  |
| 16 | PC1 | A4 | ADC12_IN7 | `/IO/A4` |  |
| 17 | PC2 | A5 | ADC12_IN8 | `/IO/A5` |  |
| 18 | PC3 | A6 | ADC12_IN9 | `/IO/A6` |  |
| 20 | PA0 | A1 | ADC12_IN1 | `/IO/A1` |  |
| 21 | PA1 | A2 | ADC12_IN2 | `/IO/A2` |  |
| 22 | PA2 | A7 | ADC1_IN3 | `/IO/A7` |  |
| 28 | PA6 | A8 | ADC2_IN3 | `/IO/A8` |  |

### Supply / safety monitoring (ADC3/4/5)

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 33 | PB1 | V_BAT_MEAS | ADC3_IN1 | `/POWER/V_BAT_MEAS` |  |
| 38 | PE7 | RELAY_IN_MEAS | ADC3_IN4 | `/SAFETY/RELAY_V_MEAS` |  |
| 39 | PE8 | LS1_FB | ADC345_IN6 | `*new* (LS1 drain divider)` |  |
| 40 | PE9 | P5V_MEAS | ADC3_IN2 | `*new* (+5V divider)` |  |
| 41 | PE10 | LS4_FB | ADC345_IN14 | `*new*` |  |
| 42 | PE11 | BOARD_ID | ADC345_IN15 | `*new* (ID divider)` |  |
| 44 | PE13 | RELAY_OUT_MEAS | ADC3_IN3 | `*new* (RELAY_OUT divider)` |  |
| 45 | PE14 | SENS5V_A_MEAS | ADC4_IN1 | `*new*` |  |
| 46 | PE15 | SENS5V_B_MEAS | ADC4_IN2 | `*new*` |  |
| 57 | PD10 | LS2_FB | ADC345_IN7 | `*new*` |  |
| 58 | PD11 | LS3_FB | ADC345_IN8 | `*new*` |  |

### Low-side drivers (TIM20)

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 1 | PE2 | L1 | TIM20_CH1 | `/IO/L1` |  |
| 2 | PE3 | L2 | TIM20_CH2 | `/IO/L2` |  |
| 10 | PF9 | LS_BKIN | TIM20_BKIN | `*new* (U21 Q)` | from watchdog Q |
| 67 | PC8 | L3 | TIM20_CH3 | `/IO/L3` |  |
| 98 | PE1 | L4 | TIM20_CH4 | `/IO/L4` |  |

### Digital inputs

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 50 | PB11 | IO4 | TIM2_CH4 | `/IO/IO4` | EXTI11; also ADC12_IN14 |
| 59 | PD12 | IO5 | TIM4_CH1 | `/IO/IO5` | EXTI12; also ADC345_IN9 |
| 60 | PD13 | IO6 | TIM4_CH2 | `/IO/IO6` | EXTI13; also ADC345_IN10 |
| 61 | PD14 | IO7 | TIM4_CH3 | `/IO/IO7` | EXTI14; also ADC345_IN11 |
| 62 | PD15 | IO8 | TIM4_CH4 | `/IO/IO8` | EXTI15 |
| 85 | PD3 | IO1 | TIM2_CH1 | `/IO/IO1` | EXTI3 |
| 86 | PD4 | IO2 | TIM2_CH2 | `/IO/IO2` | EXTI4 |
| 89 | PD7 | IO3 | TIM2_CH3 | `/IO/IO3` | EXTI7 |

### Safety chain

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 3 | PE4 | SAFE_TRIP_N | GPIO | `*new* (U21 #CLR + 10k pull-up)` | open-drain to #CLR |
| 4 | PE5 | WDG_Q_FB | GPIO | `*new* (U21 Q)` | EXTI5 |
| 30 | PC4 | HEARTBEAT | GPIO | `/SAFETY/HEARTBEAT` | software-toggled |
| 47 | PB10 | ESTOP_SENSE | GPIO | `*new*` | EXTI10 |

### Power management

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 25 | PA3 | SENS5V_B_EN | GPIO | `*new*` |  |
| 31 | PC5 | SENS5V_A_EN | GPIO | `*new*` |  |
| 68 | PC9 | PGOOD | GPIO | `/POWER/PGOOD` | input, internal pull-up |

### LEDs and buzzer

| Pin | Port | Signal | Function | Schematic net | Notes |
|---:|---|---|---|---|---|
| 53 | PB14 | RADIO_LED | GPIO | `/RADIO_LED` |  |
| 91 | PB4 | HEART_LED | GPIO | `/HEART_LED` |  |
| 93 | PB6 | STATUS_LED | GPIO | `/STATUS_LED` |  |
| 94 | PB7 | BUZZER | TIM3_CH4 | `*new* (buzzer driver)` |  |

---

## 3. Peripheral allocation

### Timers

| Timer | Use | Pins | Why |
|---|---|---|---|
| TIM20 (advanced) | L1–L4 PWM (solenoid hold current, lamp dimming) + **BKIN** from watchdog | PE2, PE3, PC8, PE1, BKIN PF9 | Hardware break forces all gates off when the watchdog trips |
| TIM2 (32-bit) | IO1–IO4 input capture | PD3, PD4, PD7, PB11 | 32 bits measures slow signals (wheel speed at walking pace) without overflow handling |
| TIM4 | IO5–IO8 input capture | PD12–PD15 | Four channels on four adjacent pins |
| TIM17 | GNSS PPS timestamp (input capture) | PB9 | Ties GNSS time to the MCU timebase for INS fusion |
| TIM3 | Buzzer PWM (CH4) | PB7 | CH1–CH3 left free |
| TIM6 | ADC1/2 trigger (TRGO, e.g. 1 kHz) | — | Deterministic sensor sampling |
| TIM7 | Scheduler tick | — | |
| **Free** | TIM1, TIM5 (32-bit), TIM8, TIM15, TIM16, HRTIM1, LPTIM1 | | For expansion |

### ADCs

| ADC | Role | Channels |
|---|---|---|
| ADC1 + ADC2 | External sensors, dual regular-simultaneous mode, triggered by TIM6 | A1–A6 on `ADC12_INx` pins (either ADC can sample them), A7 = ADC1_IN3, A8 = ADC2_IN3 |
| ADC3 | Power path | V_BAT, +5V, RELAY_IN, RELAY_OUT |
| ADC4 | Sensor supplies | SENS5V_A, SENS5V_B |
| ADC5 (or 4/5 via `ADC345` pins) | Output diagnostics + board ID | LS1–LS4 readback, BOARD_ID; internal VREFINT/temperature |

**Pedal plausibility:** put APPS1 on **A1 (PA0)** and APPS2 on **A2 (PA1)**. Sample A1 with ADC1 and A2 with ADC2 in dual mode: both values come from the same instant. They're also powered from **different sensor supplies** (see §5). Never let both ADCs convert the *same* `ADC12_INx` channel at the same time.

### Communication

| Peripheral | Use | Pins |
|---|---|---|
| FDCAN1 | CAN1 | PD0 RX / PD1 TX |
| FDCAN2 | CAN2 | PB5 RX / PB13 TX |
| FDCAN3 | CAN3 | PA8 RX / PA15 TX |
| SPI3 | IMU (ASM330LHH) + magnetometer | PC10 SCK / PC11 MISO / PC12 MOSI |
| USART1 | GNSS (NEO-M9N) | PA9 TX / PA10 RX |
| USART2 | LoRa (RAK3172) | PD5 TX / PD6 RX |
| USART3 | ELRS receiver (CRSF, 420 kbaud) | PD8 TX / PD9 RX |
| I2C4 | EEPROM + expansion header (Fm+ capable pins) | PC6 SCL / PC7 SDA |
| USB FS | Console / config / logging (CDC) | PA11 / PA12 |

**Not used and left free:** SPI1 (on PA4/PA5 via the expansion header), SPI2, SPI4, UART4/5, LPUART1, I2C1–3, SAI, QUADSPI, FMC, DACs (PA4/PA5).

### EXTI lines (each interrupt source on its own line)

| EXTI | Source | | EXTI | Source |
|---|---|---|---|---|
| 0 | IMU_INT1 (PE0) | | 8 | free |
| 1 | free | | 9 | free (PB9 uses timer capture, PC9 PGOOD polled) |
| 2 | IMU_INT2 (PD2) | | 10 | ESTOP_SENSE (PB10) |
| 3 | IO1 (PD3) | | 11 | IO4 (PB11) |
| 4 | IO2 (PD4) | | 12 | IO5 (PD12) |
| 5 | WDG_Q_FB (PE5) | | 13 | IO6 (PD13). VBUS_PRESENT (PC13) is polled |
| 6 | MAG_DRDY (PE6) | | 14 | IO7 (PD14) |
| 7 | IO3 (PD7) | | 15 | IO8 (PD15) |

### DMA (DMAMUX, 16 channels available)

ADC1/2 (dual, 1 ch), ADC3, ADC4, ADC5, SPI3 RX/TX, USART1 RX/TX, USART2 RX/TX, USART3 RX/TX, I2C4 RX/TX: 15 channels, leaving 1 spare. If you run out, drop I2C4 DMA, since the EEPROM traffic is small.

---

## 4. Full LQFP100 pin table

| Pin | Port | I/O | Signal | Function | Group | Notes |
|---:|---|---|---|---|---|---|
| 1 | PE2 | FT | **L1** | TIM20_CH1 | LS |  |
| 2 | PE3 | FT | **L2** | TIM20_CH2 | LS |  |
| 3 | PE4 | FT | **SAFE_TRIP_N** | GPIO | SAFE | open-drain to #CLR |
| 4 | PE5 | FT | **WDG_Q_FB** | GPIO | SAFE | EXTI5 |
| 5 | PE6 | FT | **MAG_DRDY** | GPIO | INS | EXTI6 |
| 6 | VBAT | — | VBAT | supply | PWR | |
| 7 | PC13 | FT | **VBUS_PRESENT** | GPIO | USB | input, polled (EXTI13 shared with IO6) |
| 8 | PC14 | FT | *reserved* | OSC32_IN | — | optional 32.768 kHz LSE (DNP) |
| 9 | PC15 | FT | *reserved* | OSC32_OUT | — | optional 32.768 kHz LSE (DNP) |
| 10 | PF9 | FT | **LS_BKIN** | TIM20_BKIN | LS | from watchdog Q |
| 11 | PF10 | FT | *spare* | — | EXP | next to HSE_IN: static use only |
| 12 | PF0 | FT_fa | **HSE_IN** | OSC_IN | SYS |  |
| 13 | PF1 | FT_a | **HSE_OUT** | OSC_OUT | SYS |  |
| 14 | PG10-NRST | — | **NRST** | NRST | SYS | SW1 + Tag-Connect |
| 15 | PC0 | FT_a | **A3** | ADC12_IN6 | AIN |  |
| 16 | PC1 | TT_a | **A4** | ADC12_IN7 | AIN |  |
| 17 | PC2 | FT_a | **A5** | ADC12_IN8 | AIN |  |
| 18 | PC3 | TT_a | **A6** | ADC12_IN9 | AIN |  |
| 19 | PF2 | FT | *spare* | — | — | between analog inputs: leave unused or static |
| 20 | PA0 | TT_a | **A1** | ADC12_IN1 | AIN |  |
| 21 | PA1 | TT_a | **A2** | ADC12_IN2 | AIN |  |
| 22 | PA2 | FT_a | **A7** | ADC1_IN3 | AIN |  |
| 23 | VSS | — | VSS | supply | PWR | |
| 24 | VDD | — | VDD | supply | PWR | |
| 25 | PA3 | TT_a | **SENS5V_B_EN** | GPIO | PWR |  |
| 26 | PA4 | TT_a | *spare* | DAC1_OUT1 / ADC2_IN17 / SPI1_NSS | EXP | expansion header |
| 27 | PA5 | TT_a | *spare* | DAC1_OUT2 / ADC2_IN13 / SPI1_SCK | EXP | expansion header |
| 28 | PA6 | TT_a | **A8** | ADC2_IN3 | AIN |  |
| 29 | PA7 | TT_a | **RADIO_NRST** | GPIO | RADIO | open-drain |
| 30 | PC4 | FT_fa | **HEARTBEAT** | GPIO | SAFE | software-toggled |
| 31 | PC5 | TT_a | **SENS5V_A_EN** | GPIO | PWR |  |
| 32 | PB0 | TT_a | **GPS_EXTINT** | GPIO | INS |  |
| 33 | PB1 | TT_a | **V_BAT_MEAS** | ADC3_IN1 | MON |  |
| 34 | PB2 | TT_a | **GPS_RESET_N** | GPIO | INS | open-drain |
| 35 | VSSA | — | VSSA | supply | PWR | |
| 36 | VREF+ | — | VREF+ | supply | PWR | |
| 37 | VDDA | — | VDDA | supply | PWR | |
| 38 | PE7 | TT_a | **RELAY_IN_MEAS** | ADC3_IN4 | MON |  |
| 39 | PE8 | FT_a | **LS1_FB** | ADC345_IN6 | MON |  |
| 40 | PE9 | FT_a | **P5V_MEAS** | ADC3_IN2 | MON |  |
| 41 | PE10 | FT_a | **LS4_FB** | ADC345_IN14 | MON |  |
| 42 | PE11 | FT_a | **BOARD_ID** | ADC345_IN15 | MON |  |
| 43 | PE12 | FT_a | **CAN_SILENT** | GPIO | CAN | shared TJA1051 S (all 3) |
| 44 | PE13 | FT_a | **RELAY_OUT_MEAS** | ADC3_IN3 | MON |  |
| 45 | PE14 | FT_a | **SENS5V_A_MEAS** | ADC4_IN1 | MON |  |
| 46 | PE15 | FT_a | **SENS5V_B_MEAS** | ADC4_IN2 | MON |  |
| 47 | PB10 | TT_a | **ESTOP_SENSE** | GPIO | SAFE | EXTI10 |
| 48 | VSS | — | VSS | supply | PWR | |
| 49 | VDD | — | VDD | supply | PWR | |
| 50 | PB11 | TT_a | **IO4** | TIM2_CH4 | IO | EXTI11 |
| 51 | PB12 | TT_a | **IMU_CS** | GPIO | INS |  |
| 52 | PB13 | TT_a | **CAN2_TX** | FDCAN2_TX | CAN |  |
| 53 | PB14 | TT_a | **RADIO_LED** | GPIO | HMI |  |
| 54 | PB15 | TT_a | **MAG_CS** | GPIO | INS |  |
| 55 | PD8 | TT_a | **ELRS_RX (MCU TX)** | USART3_TX | RADIO |  |
| 56 | PD9 | TT_a | **ELRS_TX (MCU RX)** | USART3_RX | RADIO |  |
| 57 | PD10 | FT_a | **LS2_FB** | ADC345_IN7 | MON |  |
| 58 | PD11 | TT_a | **LS3_FB** | ADC345_IN8 | MON |  |
| 59 | PD12 | TT_a | **IO5** | TIM4_CH1 | IO | EXTI12 |
| 60 | PD13 | FT_a | **IO6** | TIM4_CH2 | IO | EXTI13 |
| 61 | PD14 | TT_a | **IO7** | TIM4_CH3 | IO | EXTI14 |
| 62 | PD15 | FT_a | **IO8** | TIM4_CH4 | IO | EXTI15 |
| 63 | VSS | — | VSS | supply | PWR | |
| 64 | VDD | — | VDD | supply | PWR | |
| 65 | PC6 | FT_f | **I2C_SCL** | I2C4_SCL | I2C |  |
| 66 | PC7 | FT_f | **I2C_SDA** | I2C4_SDA | I2C |  |
| 67 | PC8 | FT_f | **L3** | TIM20_CH3 | LS |  |
| 68 | PC9 | FT_f | **PGOOD** | GPIO | PWR | input, internal pull-up |
| 69 | PA8 | FT_a | **CAN3_RX** | FDCAN3_RX | CAN |  |
| 70 | PA9 | FT_fda | **GPS_RXD (MCU TX)** | USART1_TX | INS |  |
| 71 | PA10 | FT_fda | **GPS_TXD (MCU RX)** | USART1_RX | INS |  |
| 72 | PA11 | FT_u | **USB_DM** | USB_DM | USB |  |
| 73 | PA12 | FT_u | **USB_DP** | USB_DP | USB |  |
| 74 | VSS | — | VSS | supply | PWR | |
| 75 | VDD | — | VDD | supply | PWR | |
| 76 | PA13 | FT_f | **SWDIO** | SWDIO | SYS |  |
| 77 | PA14 | FT_f | **SWCLK** | SWCLK | SYS |  |
| 78 | PA15 | FT_f | **CAN3_TX** | FDCAN3_TX | CAN |  |
| 79 | PC10 | FT | **INS_SCK** | SPI3_SCK | INS |  |
| 80 | PC11 | FT_f | **INS_MISO** | SPI3_MISO | INS |  |
| 81 | PC12 | FT | **INS_MOSI** | SPI3_MOSI | INS |  |
| 82 | PD0 | FT | **CAN1_RX** | FDCAN1_RX | CAN |  |
| 83 | PD1 | FT | **CAN1_TX** | FDCAN1_TX | CAN |  |
| 84 | PD2 | FT | **IMU_INT2** | GPIO | INS | EXTI2 |
| 85 | PD3 | FT | **IO1** | TIM2_CH1 | IO | EXTI3 |
| 86 | PD4 | FT | **IO2** | TIM2_CH2 | IO | EXTI4 |
| 87 | PD5 | FT | **RAK_RX (MCU TX)** | USART2_TX | RADIO |  |
| 88 | PD6 | FT | **RAK_TX (MCU RX)** | USART2_RX | RADIO |  |
| 89 | PD7 | FT | **IO3** | TIM2_CH3 | IO | EXTI7 |
| 90 | PB3 | FT | **SWO** | TRACESWO | SYS |  |
| 91 | PB4 | FT_c | **HEART_LED** | GPIO | HMI |  |
| 92 | PB5 | FT_f | **CAN2_RX** | FDCAN2_RX | CAN |  |
| 93 | PB6 | FT_c | **STATUS_LED** | GPIO | HMI |  |
| 94 | PB7 | FT_f | **BUZZER** | TIM3_CH4 | HMI |  |
| 95 | PB8 | FT_f | **BOOT0** | BOOT0 | SYS | PB8-BOOT0 pin |
| 96 | PB9 | FT_f | **GPS_TPS** | TIM17_CH1 | INS | input capture |
| 97 | PE0 | FT | **IMU_INT1** | GPIO | INS | EXTI0 |
| 98 | PE1 | FT | **L4** | TIM20_CH4 | LS |  |
| 99 | VSS | — | VSS | supply | PWR | |
| 100 | VDD | — | VDD | supply | PWR | |

**Summary:** 80 of the 84 I/O pins are assigned. PC14/PC15 are reserved for an optional 32.768 kHz crystal. PA4 and PA5 (DAC/ADC/SPI1-capable) and PF10 go to the expansion header. PF2 is deliberately left unused because it sits between two analog inputs.

---

## 5. Harness connector — MX23A40NF1 (U1)

Footprint layout: 2 rows × 20 columns, 2.5 mm pitch. **Odd pins are on one row and even pins on the other**, so pins *n* and *n+1* (odd/even) face each other in the same column. Differential pairs (CAN H/L) and supply/return pairs use those facing positions.

```
 column:  1    2    3    4    5    6    7    8    9    10   11   12   13   14   15   16   17   18   19   20
 odd  :   1    3    5    7    9    11   13   15   17   19   21   23   25   27   29   31   33   35   37   39
 even :   2    4    6    8    10   12   14   16   18   20   22   24   26   28   30   32   34   36   38   40
          |-- power ------|-- actuators -----|-- CAN ---------|-- sensors (rail A / rail B) ---|-- digital IO -----|
```

| Pin | Signal | Schematic net | Pin | Signal | Schematic net |
|---:|---|---|---:|---|---|
| 1 | BATT+ (ECU supply) | `+BATT` | 2 | BATT+ (ECU supply) | `+BATT` |
| 3 | GND (power) | `GND` | 4 | GND (power) | `GND` |
| 5 | ACT_SUPPLY_IN (relay input) | `/SAFETY/RELAY_IN` | 6 | ACT_SUPPLY_IN | `/SAFETY/RELAY_IN` |
| 7 | ACT_SUPPLY_OUT (relay switched) | `/SAFETY/RELAY_OUT` | 8 | ACT_SUPPLY_OUT | `/SAFETY/RELAY_OUT` |
| 9 | LS1 (low-side output) | `/IO/LS1` | 10 | LS2 | `/IO/LS2` |
| 11 | LS3 | `/IO/LS3` | 12 | LS4 | `/IO/LS4` |
| 13 | ESTOP_A (loop out) | *new* | 14 | ESTOP_B (loop return) | *new* |
| 15 | CAN1_H | `/CAN1/CAN+` | 16 | CAN1_L | `/CAN1/CAN-` |
| 17 | CAN2_H | `/CAN2/CAN+` | 18 | CAN2_L | `/CAN2/CAN-` |
| 19 | CAN3_H | `/CAN3/CAN+` | 20 | CAN3_L | `/CAN3/CAN-` |
| 21 | SENS_5V_A | *new* | 22 | SENS_GND_A | `GND` (star point) |
| 23 | AIN1 (APPS1) | `/IO/AIN1` | 24 | AIN3 (brake pressure 1) | `/IO/AIN3` |
| 25 | AIN5 | `/IO/AIN5` | 26 | AIN7 | `/IO/AIN7` |
| 27 | SENS_5V_B | *new* | 28 | SENS_GND_B | `GND` (star point) |
| 29 | AIN2 (APPS2) | `/IO/AIN2` | 30 | AIN4 (brake pressure 2 / spare) | `/IO/AIN4` |
| 31 | AIN6 | `/IO/AIN6` | 32 | AIN8 | `/IO/AIN8` |
| 33 | GPIO1 | `/IO/GPIO1` | 34 | GPIO2 | `/IO/GPIO2` |
| 35 | GPIO3 | `/IO/GPIO3` | 36 | GPIO4 | `/IO/GPIO4` |
| 37 | GPIO5 | `/IO/GPIO5` | 38 | GPIO6 | `/IO/GPIO6` |
| 39 | GPIO7 | `/IO/GPIO7` | 40 | GPIO8 | `/IO/GPIO8` |

**Why this order:**
- **High current at one end, low-level signals at the other.** Solenoid switching currents never run past the sensor pins, and the harness splits cleanly into a power bundle and a signal bundle.
- **Two sensor groups.** Odd AIN channels (1, 3, 5, 7) are powered from SENS_5V_A; even channels (2, 4, 6, 8) from SENS_5V_B. Each group has its own return. **APPS1 = AIN1 on rail A and APPS2 = AIN2 on rail B**, so a short on one sensor's supply can't corrupt both pedal signals. AIN1/AIN2 map to MCU A1/A2 (PA0/PA1, `ADC12` pins) for simultaneous sampling.
- **CAN H/L face each other** in one column, so the twisted pair stays twisted up to the connector.
- **The E-stop loop** (pins 13/14) is wired in series with the relay coil. Opening it drops the relay regardless of firmware, and ESTOP_SENSE tells firmware it happened.
- **Doubled pins** for BATT+, GND, ACT_SUPPLY_IN and ACT_SUPPLY_OUT share current and add redundancy.

**All 40 pins are used.** If you need spares, a second connector is the clean way to get them. Alternatively, merge SENS_GND_A/B into GND, or drop AIN7/AIN8.

> ⚠️ **Check the MX23A contact current rating** against your loads before committing. ACT_SUPPLY_OUT carries the sum of all four low-side loads. If the per-contact rating is a few amps, two pins won't be enough for 4 × 2 A, and the actuator supply should move to a separate power connector.

---

## 6. Internal headers (inside the enclosure)

| Header | Pins | Notes |
|---|---|---|
| J1 Tag-Connect TC2030 (exists) | 3V3, SWDIO (PA13), NRST, SWCLK (PA14), GND, SWO (PB3) | |
| J2 Tag-Connect (RAK3172, exists) | as above, for the radio module | |
| **ELRS receiver** (*new*, 4-pin) | +5V, GND, MCU TX → RX (PD8), MCU RX ← TX (PD9) | CRSF at 420 kbaud; full-duplex receivers |
| **Expansion** (*new*, 8-pin) | +3.3V, +5V, GND, I2C4 SCL (PC6), I2C4 SDA (PC7), PA4, PA5, PF10 | PA4/PA5: DAC1_OUT1/2, ADC2, SPI1. PF10: static use only (next to HSE) |

---

## 7. Reset and boot behaviour

| Concern | Situation | Handling |
|---|---|---|
| CAN TX at reset | PD1/PB13 are floating (analog) until init; PA15 has an internal pull-up at reset | The TJA1051 TXD pin has an internal pull-up, so all buses stay recessive |
| UCPD dead-battery pull-downs | A high level on PA9/PA10 (GNSS UART idle-high) enables 5.1 kΩ pull-downs on PB6/PB4 | Only LEDs are on PB4/PB6. Set `PWR_CR3.UCPD1_DBDIS = 1` first thing in `main()`. **Never put a CAN TX on PB4/PB6**, which is why FDCAN2 TX is on PB13 rather than PB6 |
| Heartbeat glitch | Pins with reset pull-ups (PA13, PA15, PB4) could give U21 a rising edge at boot and close the relay briefly | HEARTBEAT is on PC4 (analog at reset, held low by R84) |
| Heartbeat source | A timer PWM would keep toggling if the firmware hangs | **Toggle HEARTBEAT in software** from the main loop, after the safety checks pass |
| Low-side gates at reset | L1–L4 floating | Existing 10 kΩ gate pull-downs keep them off; TIM20 BKIN adds a hardware off-path |
| BOOT0 | PB8 doubles as BOOT0 (SW2 + R40) | Keep it as BOOT0 only |
| PC13–PC15 | Supplied through the backup power switch | Inputs only (VBUS_PRESENT is an input); don't drive LEDs from these |
| SWD | PA13/PA14/PB3 at reset | JTAG pins PA15/PB4 are reused, so SWD only (no JTAG) |

**GPIO speed:** configure all slow outputs (LEDs, chip selects, enables, heartbeat, CAN_SILENT) at *low* speed to reduce edge noise. Use *high* speed only for SPI3 and the timer outputs.

---

## 8. Schematic changes needed to implement this

**Wiring:**
- [ ] Wire every pin in §4 to its net via hierarchical labels; place no-connect flags on PF2, PC14, PC15 (unless the LSE is fitted).

**INS:**
- [ ] Add a magnetometer (e.g. LIS2MDL) on SPI3 with MAG_CS (PB15) and MAG_DRDY (PE6). This completes the 9-axis requirement in the README.
- [ ] Route ASM330LHH INT2 to PD2.
- [ ] Route NEO-M9N RESET_N to PB2 (open-drain, keep the SAFEBOOT test point).

**CAN:**
- [ ] Tie the S pin (pin 8) of U12/U14/U16 to CAN_SILENT (PE12), with a 10 kΩ pull-down so they default to normal mode.

**Safety:**
- [ ] U21 #CLR: replace the tie-high with a 10 kΩ pull-up to +3.3V plus SAFE_TRIP_N (PE4, open-drain), so firmware can force a trip.
- [ ] U21 Q also goes to LS_BKIN (PF9) and WDG_Q_FB (PE5).
- [ ] E-stop loop in series with the relay coil, out to connector pins 13/14, plus ESTOP_SENSE (PB10) through a divider or clamp.
- [ ] RELAY_OUT divider to PE13. Keep the existing RELAY_IN divider (`RELAY_V_MEAS`) on PE7.

**Diagnostics:**
- [ ] LS1–LS4 drain dividers (e.g. 100k/8.2k + 100 nF) to PE8, PD10, PD11, PE10.
- [ ] +5V divider to PE9.
- [ ] Board-ID divider to PE11 (one resistor value per board revision).

**Sensor supplies:**
- [ ] Two protected 5 V sensor supplies (A/B) with enables PC5/PA3 and sense dividers to PE14/PE15.

**HMI:**
- [ ] Buzzer driver: N-MOSFET + magnetic buzzer from +5V, flyback diode, gate on PB7.
- [ ] LEDs: series resistors; POWER LED from +3.3V directly; HEART/STATUS/RADIO on PB4/PB6/PB14.

**Headers:**
- [ ] ELRS 4-pin header on USART3; expansion header (§6).

**Power:**
- [ ] PGOOD to PC9 (the internal pull-up is enough).

**Optional:**
- [ ] 32.768 kHz crystal on PC14/PC15 (DNP), for an RTC that keeps time without GNSS.

---

## 9. Firmware initialisation notes

1. First instruction: `PWR_CR3 |= PWR_CR3_UCPD1_DBDIS`.
2. Clocks: SYSCLK 170 MHz from the PLL using the **HSE crystal**. FDCAN kernel clock from the HSE or PLLQ (crystal accuracy is needed for CAN bit timing). USB from HSI48 with CRS synced to USB SOF.
3. Configure TIM20 BKIN polarity so that **watchdog Q low = break active** → MOE cleared → L1–L4 forced low. Enable automatic output re-enable only if you want automatic recovery; for a safety output, prefer manual re-arm.
4. Start ADC1/2 dual regular-simultaneous mode on the TIM6 trigger with DMA, then ADC3/4/5 in scan mode at a slower rate.
5. Start the heartbeat only after self-tests pass (supplies within limits, CAN up, IMU responding, relay readback consistent).
6. CubeMX can import this table: create the project for the STM32G474VETx and assign pins as in §4. It also checks AF conflicts for you; the AF numbers are in DS12288 Table 13.

---

## 10. Assumptions and things to verify

- The AF and analog channel data were extracted from DS12288 Rev 6 text. Cross-check in CubeMX before routing the board.
- MX23A40NF1 contact current rating (§5) and physical row orientation (which row faces the PCB edge) must be confirmed from the JAE drawing.
- The sensor-supply, readback, e-stop and buzzer circuits are proposed, not designed; their values still need sizing.
- PA9/PA10 are also the USB-PD DBCC pins. That's harmless here because USB-PD isn't used and DBDIS is set at boot.
