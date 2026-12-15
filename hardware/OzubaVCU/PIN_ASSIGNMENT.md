# OzubaVCU — MCU pin assignment and connector pinout

**MCU:** STM32F407VETx (LQFP100), U2 · **HSE:** X1, 16 MHz · **LSE:** U14, 32.768 kHz · **Harness connector:** JAE MX23A40NF1 (40 pins), U1

Pin numbers and alternate functions come from the STM32F407xx datasheet (DS8626, LQFP100 pinout and alternate-function table). The `Net` column uses the hierarchical label names on the MCU sheet (e.g. `INS_SCK`, `RADIO_TX`, `CAN1_TX`). This revision is the **placement-driven remap**: each signal leaves U2 on the side that faces its destination on the PCB.

### Placement this pinout is built for

U2 is rotated 45°, so each side of pins faces a diagonal of the board:

| U2 side | Pins | Faces | Destinations |
|---|---|---|---|
| NE | 76–100 | up-right | SD card, USB, IMU (U4), GPS (U5), safety heartbeat (U21) |
| N corner + NW | 92–100, 1–7 | up / up-left | CAN1 transceiver (U3), low-side drivers (U8–U11) |
| NW | 8–25 | up-left / left | crystals, analog front end (U6/U7) |
| SW | 26–50 | down-left | GPIO front end (R97…, D39…), internal ADC measurements |
| SE | 51–75 | down-right | CAN2 transceiver (U17, via the S corner), LEDs, radio (U16), SWD |

The pins along each side are ordered like their destinations, so fan-outs don't cross. For example, on the SE side the LED pins are nearest the S corner (they go down) and the radio pins are nearest the E corner (they go right). The one long run left is CAN2 (PB12–PB15 + PD8 → U17), about 35 mm. Keep it on an inner layer.

### Design rules

1. **Fixed-pin peripherals go first.** On the F407, SDIO, USB OTG_FS, SWD and the oscillators can only use one set of pins. SDIO takes PC8–PC12 and PD2.
2. **Each peripheral instance has a single owner.** No two functions share a timer channel, a DMA stream or an EXTI line (see §3).
3. **The 8 external analog inputs use ADC123 pins** (PA0–PA3, PC0–PC3), so ADC1, ADC2 or ADC3 can each convert any of them. They're interchangeable, so A1–A8 can be permuted freely if it helps routing.
4. **Every harness digital channel is on a timer channel, and IO1–IO4 are also on ADC channels.** IO1–IO8 can each do input capture or PWM, IO1–IO4 can also be read as analog inputs, and each IO has its own EXTI line.
5. **TIM2 (32-bit) is the INS timebase.** It captures the GPS PPS in hardware. The IMU is timestamped from its data-ready interrupt (reads TIM2 in the ISR) plus the ASM330's own FIFO timestamp (25 µs LSB).
6. **The safety heartbeat stays on a plain GPIO.** It must be toggled by software. A timer PWM would keep running after the firmware hangs and the relay would never drop out.

---

## 1. MCU pins by subsystem

### System / debug

| Pin | Port | Net | Function |
|---:|---|---|---|
| 12 | PH0 | `HSE_IN` | OSC_IN (16 MHz) |
| 13 | PH1 | `HSE_OUT` | OSC_OUT |
| 8 | PC14 | `LSE_IN` | OSC32_IN, 32.768 kHz for the RTC |
| 9 | PC15 | `LSE_OUT` | OSC32_OUT |
| 14 | NRST | `NRST` | Reset |
| 94 | BOOT0 | `BOOT0` | 10 k pull-down |
| 37 | PB2 | — (BOOT1) | 10 k pull-down (R25), so BOOT0 = 1 always selects the system bootloader, never SRAM |
| 72 | PA13 | `SWDIO` | SWDIO |
| 76 | PA14 | `SWCLK` | SWCLK |
| 6 | VBAT | `+3.3V_AON` | Backup domain |

**SWO is not available**: PB3 is the IMU SPI clock. J1 pin 6 (SWO) is left unconnected. Use SEGGER RTT (or semihosting) over plain SWD for debug output. PB3/PB4 are JTAG pins after reset. SWD-only debugging leaves them free, so configure them as SPI1 at boot.

Clock tree: 16 MHz HSE, PLLM = 8, PLLN = 168, PLLP = 2, PLLQ = 7. That gives SYSCLK 168 MHz, an exact 48 MHz for USB/SDIO, APB2 84 MHz and APB1 42 MHz.

### USB (OTG_FS, device)

| Pin | Port | Net | Function |
|---:|---|---|---|
| 70 | PA11 | `USB_D-` | OTG_FS_DM |
| 71 | PA12 | `USB_D+` | OTG_FS_DP |
| 87 | PD6 | `USB_VBUS_PRESENT` | GPIO input, **polled** (5 V-tolerant). EXTI6 belongs to IO1 |

Keep OTG_FS VBUS sensing **disabled** (`vbus_sensing_enable = DISABLE`). The 10 k/10 k divider (R71/R72) gives ≈2.5 V, too low for the hardware comparator on PA9. The divider is deliberately low-impedance: it also bleeds the reverse leakage of D25 so that `USB_VBUS_PRESENT` doesn't read high with the cable unplugged.

**Bench power from USB:** D25 (1N5819WS, LCSC C191023, Schottky VBUS → `+5V`) lets the board run from USB alone. `+5V` is then ≈4.6 V and the buck output wins whenever the vehicle supply is present (5.0 V > VBUS − V<sub>F</sub>), so a laptop on USB doesn't power the ECU in the vehicle. On USB power only:
- `+3.3V_AON` (U12, fed from `KL30_SAFE`) is off. The RTC still runs from VDD while powered, but nothing is retained after unplugging, and the GPS cold-starts.
- The relay coil (5 V) still pulls in, so with the harness connected a running heartbeat closes `RELAY_OUT`. Firmware should not start the heartbeat when `USB_VBUS_PRESENT` is set and the battery is absent.
- Treat `V_BAT_MEAS` < 6 V as "USB bench power", not as a weak battery.

### SD card (SDIO, 4-bit)

| Pin | Port | Net | Function |
|---:|---|---|---|
| 65 | PC8 | `SD_D0` | SDIO_D0 |
| 66 | PC9 | `SD_D1` | SDIO_D1 |
| 78 | PC10 | `SD_D2` | SDIO_D2 |
| 79 | PC11 | `SD_D3` | SDIO_D3 |
| 80 | PC12 | `SD_CK` | SDIO_CK |
| 83 | PD2 | `SD_CMD` | SDIO_CMD |
| 84 | PD3 | `SD_DETECT` | GPIO input, EXTI3 (card-detect switch to GND) |

### CAN (bxCAN, classic CAN 2.0B)

| Pin | Port | Net | Function |
|---:|---|---|---|
| 95 | PB8 | `CAN1_RX` | CAN1_RX |
| 96 | PB9 | `CAN1_TX` | CAN1_TX |
| 98 | PE1 | `CAN1_STB_N` | GPIO out, push-pull |
| 2 | PE3 | `CAN1_EN` | GPIO out, push-pull |
| 97 | PE0 | `CAN1_ERR_N` | GPIO in, **polled** (EXTI0 belongs to IO3) |
| 51 | PB12 | `CAN2_RX` | CAN2_RX |
| 52 | PB13 | `CAN2_TX` | CAN2_TX |
| 53 | PB14 | `CAN2_STB_N` | GPIO out, push-pull |
| 54 | PB15 | `CAN2_EN` | GPIO out, push-pull |
| 55 | PD8 | `CAN2_ERR_N` | GPIO in, EXTI8 |

The F407 has **no CAN-FD** and only two CANs. CAN2 is a slave of CAN1: keep the CAN1 clock enabled and split the 28 filter banks (`SlaveStartFilterBank`).

None of the STB_N/EN pins is pulled high at reset (all are plain PB/PE GPIOs, floating input after reset). The TJA1043 internal pull-downs therefore hold the transceivers in Standby with INH high while the MCU boots.

**TJA1043 mode control** (per transceiver):

| STB_N | EN | Mode | INH |
|:-:|:-:|---|---|
| 1 | 1 | Normal | high |
| 1 | 0 | Listen-only (use it for RTC-timed wake-ups so the ECU doesn't wake the vehicle bus) | high |
| 0 | 0 | Standby (bus wake-up armed) | high |
| 0 | 1 | Go-to-sleep → Sleep | **floating** → buck can turn off |

INH of each transceiver goes to `CAN1_WAKE` / `CAN2_WAKE` on the POWER sheet (diode-OR on the buck EN, together with KL15 and `RTC_WAKE`). To power down, put **both** transceivers in Go-to-sleep. ERR_N flags a bus fault in Normal mode and the wake-up source after a wake-up. Read it at boot and poll it periodically.

### INS (ASM330LHH on SPI1, NEO-M9N on USART1)

| Pin | Port | Net | Function |
|---:|---|---|---|
| 89 | PB3 | `INS_SCK` | SPI1_SCK (AF5, APB2, up to 10 MHz for the ASM330) |
| 90 | PB4 | `INS_MISO` | SPI1_MISO |
| 91 | PB5 | `INS_MOSI` | SPI1_MOSI |
| 88 | PD7 | `INS_CS` | GPIO output (software NSS) |
| 85 | PD4 | `INS_IMU_INT` | GPIO in, EXTI4 (ISR latches TIM2->CNT) |
| 77 | PA15 | `INS_GPS_TPS` | **TIM2_CH1** input capture of the PPS |
| 67 | PA8 | `INS_GPS_EXTINT` | GPIO output (time-mark / wake pulse to the GPS) |
| 68 | PA9 | `INS_RX` | USART1_TX → GPS RXD |
| 69 | PA10 | `INS_TX` | USART1_RX ← GPS TXD |

TIM2 runs free as a 32-bit counter (84 MHz or prescaled to 1 MHz). The PPS is captured in hardware, and that disciplines the TIM2 ↔ GPS-time relation. IMU samples are timestamped in the EXTI4 ISR and refined with the ASM330 FIFO timestamps. The GPS records the exact GNSS time of each EXTINT edge itself, so EXTINT doesn't need a timer output.

*If hardware IMU capture is wanted later:* PB10 (TIM2_CH3) is free. Route `INS_IMU_INT` there instead, at the cost of a ~30 mm run from the S corner.

### Radio (RAK3172 on USART6)

| Pin | Port | Net | Function |
|---:|---|---|---|
| 63 | PC6 | `RADIO_TX` | USART6_TX → RAK3172 PA3 / UART2_RX (pin 1) |
| 64 | PC7 | `RADIO_RX` | USART6_RX ← RAK3172 PA2 / UART2_TX (pin 2) |
| 60 | PD13 | `RADIO_RST` | GPIO out, **open-drain** → RAK3172 NRST (pin 22, 10 k pull-up R7, button SW3) |
| 58 | PD11 | `RADIO_BOOT0` | GPIO out, push-pull → R117 1 k → RAK3172 BOOT0 (pin 21, 10 k pull-down R13, button SW4) |

The radio UART is on the module's **UART2 (PA2/PA3)**, because it is one of the two UARTs the STM32WL ROM bootloader listens on (USART1 on PA9/PA10, USART2 on PA2/PA3). UART1 on PB6/PB7 is unused, and so is the bootloader's other UART. UART2 is also the default AT-command port of the stock RUI3 firmware.

**In-system reflash of the radio from the MCU:**
1. Drive `RADIO_BOOT0` high and pull `RADIO_RST` low for at least 1 ms, then release `RADIO_RST`. The STM32WL starts in its ROM bootloader.
2. Reconfigure USART6 to **8E1** (even parity) at up to 115200 baud and send `0x7F` for auto-baud. Wait for ACK `0x79`.
3. Use the AN3155 USART protocol (erase, write memory, go) to load the image. The MCU can forward it from USB or the SD card.
4. Drive `RADIO_BOOT0` low and pulse `RADIO_RST` to start the new firmware. Set USART6 back to 8N1.

Notes:
- Keep PD13 open-drain. It must never drive NRST high against SW3 or the TC2030 debugger.
- R117 limits the current to 3.3 mA if SW4 is pressed while PD11 drives low. With PD11 high, BOOT0 sits at 3.0 V (R117/R13 divider), above the STM32WL's 0.7·VDD threshold.
- After an F407 reset both pins float, so R7 and R13 keep the radio running its application.
- The bootloader only runs from the BOOT0 pin if the WL's option bytes are left at their defaults (nSWBOOT0 = 1). Don't change them in the radio firmware.

The RAK3172 STATUS output drives the radio LED (D4) directly; the MCU doesn't read it.

### IO — analog (A1–A8)

All are on ADC123 channels. Triple-ADC simultaneous mode can convert three inputs at once.

| Pin | Port | Net | ADC channel |
|---:|---|---|---|
| 23 | PA0 | `A1` | ADC123_IN0 |
| 24 | PA1 | `A2` | ADC123_IN1 |
| 25 | PA2 | `A3` | ADC123_IN2 |
| 26 | PA3 | `A4` | ADC123_IN3 |
| 15 | PC0 | `A5` | ADC123_IN10 |
| 16 | PC1 | `A6` | ADC123_IN11 |
| 17 | PC2 | `A7` | ADC123_IN12 |
| 18 | PC3 | `A8` | ADC123_IN13 |

### IO — digital (IO1–IO8)

| Pin | Port | Net | Timer | ADC | EXTI |
|---:|---|---|---|---|---|
| 31 | PA6 | `IO1` | TIM3_CH1 (alt TIM13_CH1) | ADC12_IN6 | 6 |
| 32 | PA7 | `IO2` | TIM3_CH2 (alt TIM14_CH1) | ADC12_IN7 | 7 |
| 35 | PB0 | `IO3` | TIM3_CH3 | ADC12_IN8 | 0 |
| 36 | PB1 | `IO4` | TIM3_CH4 | ADC12_IN9 | 1 |
| 40 | PE9 | `IO5` | TIM1_CH1 | — | 9 |
| 42 | PE11 | `IO6` | TIM1_CH2 | — | 11 |
| 44 | PE13 | `IO7` | TIM1_CH3 | — | 13 |
| 45 | PE14 | `IO8` | TIM1_CH4 | — | 14 |

- **Quadrature encoder** inputs are IO1/IO2 (TIM3) and IO5/IO6 (TIM1). STM32 encoder mode only uses CH1/CH2.
- **IO1–IO4 are not 5 V-tolerant** (analog-capable pins). The input clamp (BAV99) must go to 3.3 V. The 10 k series resistor limits the injected current.
- The 10 k / 10 nF front end (τ ≈ 100 µs) doubles as the anti-alias filter when IO1–IO4 are used as analog inputs.

### IO — low-side gates (L1–L4)

| Pin | Port | Net | Timer |
|---:|---|---|---|
| 92 | PB6 | `L1` | TIM4_CH1 |
| 93 | PB7 | `L2` | TIM4_CH2 |
| 4 | PE5 | `L3` | TIM9_CH1 |
| 5 | PE6 | `L4` | TIM9_CH2 |

The gates are now on the N corner, which faces the drivers. Run TIM4 and TIM9 at the same frequency. For a hardware-synchronous start, slave both to the same trigger: TIM4 ITR1 and TIM9 ITR0 are both TIM2. TIM1_BKIN is no longer used for these outputs. The safety relay is the hardware shut-off path.

### Power / safety

| Pin | Port | Net | Function |
|---:|---|---|---|
| 86 | PD5 | `HEARTBEAT` | **Plain GPIO**, toggled by software (never a timer PWM). Goes north to U21 |
| 29 | PA4 | `V_BAT_MEAS` | ADC12_IN4. `KL30_SAFE` through R81 150 k / R82 10 k (÷16, full scale ≈ 52.8 V), R83 1 k + C73 filter |
| 7 | PC13 | `RTC_WAKE` | RTC alarm output (RTC_AF1), only possible pin, backup domain |

**Not implemented in this revision** (pins kept free for them):
- **KL15 sense → PC5** (ADC12_IN15, EXTI5). KL15 only goes to the buck EN diode-OR, so firmware can't tell ignition-on from a CAN or RTC wake-up. It needs a divider with a clamp (e.g. 100 k / 22 k); PC5 isn't 5 V-tolerant.
- **Buck PGOOD → PE2** (EXTI2). U20 PGOOD is unconnected. If it's added, it's open-drain: use a 10 k pull-up to `+3.3V`.

`+3.3V_AON` comes from U12 (TLE42662), which runs from `KL30_SAFE` with INH tied to `KL30_SAFE`, so it is on whenever the battery is connected. It feeds VBAT and the GPS V_BCKP. JP1 (open) can bridge it to `+3.3V`.

### LEDs

| Pin | Port | Net |
|---:|---|---|
| 56 | PD9 | `STATUS_LED` |
| 57 | PD10 | `HEART_LED` |

### Spare pins

The harness connector has two free pins (9 and 11). The spares marked ★ are the best candidates to bring out for extra external functions.

| Pin | Port | Best use |
|---:|---|---|
| 33 | PC4 | ★ ADC12_IN14 (e.g. relay-output readback or a sensor-supply readback) |
| 34 | PC5 | ADC12_IN15 / EXTI5 (reserved for KL15 sense) |
| 1 | PE2 | GPIO / EXTI2 (reserved for buck PGOOD) |
| 30 | PA5 | ★ DAC_OUT2 / ADC12_IN5 (analog out or another analog in) |
| 59 | PD12 | GPIO, EXTI12 |
| 61 | PD14 | ★ TIM4_CH3 (PWM / capture) |
| 62 | PD15 | ★ TIM4_CH4 (PWM / capture) |
| 47 | PB10 | I2C2_SCL / USART3_TX / TIM2_CH3 (IMU capture alternative) |
| 48 | PB11 | I2C2_SDA / USART3_RX / TIM2_CH4 |
| 81 | PD0 | GPIO |
| 82 | PD1 | GPIO |
| 3 | PE4 | GPIO |
| 38 | PE7 | GPIO (TIM1_ETR) |
| 39 | PE8 | GPIO |
| 41 | PE10 | GPIO |
| 43 | PE12 | GPIO |
| 46 | PE15 | GPIO |
| 37 | PB2 | GPIO after boot (BOOT1, keep the pull-down) |

---

## 2. Full LQFP100 pin table

| Pin | Port | Net | AF / mode |
|---:|---|---|---|
| 1 | PE2 | — | spare (reserved for PGOOD) |
| 2 | PE3 | `CAN1_EN` | GPIO out |
| 3 | PE4 | — | spare |
| 4 | PE5 | `L3` | TIM9_CH1 |
| 5 | PE6 | `L4` | TIM9_CH2 |
| 6 | VBAT | `+3.3V_AON` | |
| 7 | PC13 | `RTC_WAKE` | RTC_AF1 (RTC alarm out) |
| 8 | PC14 | `LSE_IN` | OSC32_IN |
| 9 | PC15 | `LSE_OUT` | OSC32_OUT |
| 10 | VSS | `GND` | |
| 11 | VDD | `+3.3V` | |
| 12 | PH0 | `HSE_IN` | OSC_IN |
| 13 | PH1 | `HSE_OUT` | OSC_OUT |
| 14 | NRST | `NRST` | |
| 15 | PC0 | `A5` | ADC123_IN10 |
| 16 | PC1 | `A6` | ADC123_IN11 |
| 17 | PC2 | `A7` | ADC123_IN12 |
| 18 | PC3 | `A8` | ADC123_IN13 |
| 19 | VDD | `+3.3V` | |
| 20 | VSSA | `GND` | |
| 21 | VREF+ | `+3.3VADC` | |
| 22 | VDDA | `+3.3VADC` | |
| 23 | PA0 | `A1` | ADC123_IN0 |
| 24 | PA1 | `A2` | ADC123_IN1 |
| 25 | PA2 | `A3` | ADC123_IN2 |
| 26 | PA3 | `A4` | ADC123_IN3 |
| 27 | VSS | `GND` | |
| 28 | VDD | `+3.3V` | |
| 29 | PA4 | `V_BAT_MEAS` | ADC12_IN4 |
| 30 | PA5 | — | spare (DAC_OUT2 / ADC12_IN5) |
| 31 | PA6 | `IO1` | TIM3_CH1 / ADC12_IN6 |
| 32 | PA7 | `IO2` | TIM3_CH2 / ADC12_IN7 |
| 33 | PC4 | — | spare (ADC12_IN14) |
| 34 | PC5 | — | spare (reserved for KL15 sense, ADC12_IN15) |
| 35 | PB0 | `IO3` | TIM3_CH3 / ADC12_IN8 |
| 36 | PB1 | `IO4` | TIM3_CH4 / ADC12_IN9 |
| 37 | PB2 | — | BOOT1, 10 k pull-down (R25) |
| 38 | PE7 | — | spare |
| 39 | PE8 | — | spare |
| 40 | PE9 | `IO5` | TIM1_CH1 |
| 41 | PE10 | — | spare |
| 42 | PE11 | `IO6` | TIM1_CH2 |
| 43 | PE12 | — | spare |
| 44 | PE13 | `IO7` | TIM1_CH3 |
| 45 | PE14 | `IO8` | TIM1_CH4 |
| 46 | PE15 | — | spare |
| 47 | PB10 | — | spare (I2C2_SCL / USART3_TX / TIM2_CH3) |
| 48 | PB11 | — | spare (I2C2_SDA / USART3_RX / TIM2_CH4) |
| 49 | VCAP_1 | 2.2 µF → `GND` | |
| 50 | VDD | `+3.3V` | |
| 51 | PB12 | `CAN2_RX` | CAN2_RX |
| 52 | PB13 | `CAN2_TX` | CAN2_TX |
| 53 | PB14 | `CAN2_STB_N` | GPIO out |
| 54 | PB15 | `CAN2_EN` | GPIO out |
| 55 | PD8 | `CAN2_ERR_N` | GPIO in, EXTI8 |
| 56 | PD9 | `STATUS_LED` | GPIO out |
| 57 | PD10 | `HEART_LED` | GPIO out |
| 58 | PD11 | `RADIO_BOOT0` | GPIO out |
| 59 | PD12 | — | spare |
| 60 | PD13 | `RADIO_RST` | GPIO out (OD) |
| 61 | PD14 | — | spare (TIM4_CH3) |
| 62 | PD15 | — | spare (TIM4_CH4) |
| 63 | PC6 | `RADIO_TX` | USART6_TX |
| 64 | PC7 | `RADIO_RX` | USART6_RX |
| 65 | PC8 | `SD_D0` | SDIO_D0 |
| 66 | PC9 | `SD_D1` | SDIO_D1 |
| 67 | PA8 | `INS_GPS_EXTINT` | GPIO out |
| 68 | PA9 | `INS_RX` | USART1_TX |
| 69 | PA10 | `INS_TX` | USART1_RX |
| 70 | PA11 | `USB_D-` | OTG_FS_DM |
| 71 | PA12 | `USB_D+` | OTG_FS_DP |
| 72 | PA13 | `SWDIO` | SWDIO |
| 73 | VCAP_2 | 2.2 µF → `GND` | |
| 74 | VSS | `GND` | |
| 75 | VDD | `+3.3V` | |
| 76 | PA14 | `SWCLK` | SWCLK |
| 77 | PA15 | `INS_GPS_TPS` | TIM2_CH1 |
| 78 | PC10 | `SD_D2` | SDIO_D2 |
| 79 | PC11 | `SD_D3` | SDIO_D3 |
| 80 | PC12 | `SD_CK` | SDIO_CK |
| 81 | PD0 | — | spare |
| 82 | PD1 | — | spare |
| 83 | PD2 | `SD_CMD` | SDIO_CMD |
| 84 | PD3 | `SD_DETECT` | GPIO in, EXTI3 |
| 85 | PD4 | `INS_IMU_INT` | GPIO in, EXTI4 |
| 86 | PD5 | `HEARTBEAT` | GPIO out |
| 87 | PD6 | `USB_VBUS_PRESENT` | GPIO in (polled) |
| 88 | PD7 | `INS_CS` | GPIO out |
| 89 | PB3 | `INS_SCK` | SPI1_SCK |
| 90 | PB4 | `INS_MISO` | SPI1_MISO |
| 91 | PB5 | `INS_MOSI` | SPI1_MOSI |
| 92 | PB6 | `L1` | TIM4_CH1 |
| 93 | PB7 | `L2` | TIM4_CH2 |
| 94 | BOOT0 | `BOOT0` | |
| 95 | PB8 | `CAN1_RX` | CAN1_RX |
| 96 | PB9 | `CAN1_TX` | CAN1_TX |
| 97 | PE0 | `CAN1_ERR_N` | GPIO in (polled) |
| 98 | PE1 | `CAN1_STB_N` | GPIO out |
| 99 | VSS | `GND` | |
| 100 | VDD | `+3.3V` | |

---

## 3. Resource allocation (conflict check)

### Timers

| Timer | Width / bus | Owner |
|---|---|---|
| TIM1 | 16-bit, APB2 | IO5–IO8 (CH1–4) |
| TIM2 | 32-bit, APB1 | INS timebase, PPS capture (CH1 on PA15) |
| TIM3 | 16-bit, APB1 | IO1–IO4 (CH1–4) |
| TIM4 | 16-bit, APB1 | L1/L2 (CH1/2); CH3/4 spare on PD14/PD15 |
| TIM9 | 16-bit, APB2 | L3/L4 (CH1/2) |
| TIM5 | 32-bit | free (no pins: PA0–3 are analog). Internal µs tick / scheduler |
| TIM6 / TIM7 | basic | free: ADC trigger (TRGO) / RTOS tick |
| TIM8 | advanced | free (no usable CH pins) |
| TIM10–14 | 16-bit | free, internal use only |

### DMA2 (one owner per stream)

| Stream | Channel | Request |
|---|---|---|
| S0 | 3 | SPI1_RX (IMU) |
| S1 | 5 | USART6_RX (radio) |
| S2 | 4 | USART1_RX (GPS) |
| S3 | 4 | SDIO |
| S4 | 0 | ADC1 (dual/triple mode: carries ADC2/ADC3 data too) |
| S5 | 3 | SPI1_TX (IMU) |
| S6 | 5 | USART6_TX (radio) |
| S7 | 4 | USART1_TX (GPS) |

ADC2/ADC3 have no independent DMA stream left. Run them in dual/triple mode through the ADC1/common DMA.

### DMA1

Free for an expansion USART3 (S1/S3 ch4) or I2C2 (S2/S7 ch7) on PB10/PB11.

### EXTI lines (one port per line)

| Line | Pin | Signal |
|---|---|---|
| 0 | PB0 | IO3 |
| 1 | PB1 | IO4 |
| 2 | — | free (PE2 reserved for PGOOD) |
| 3 | PD3 | SD_DETECT |
| 4 | PD4 | IMU_INT |
| 5 | — | free (PC5 reserved for KL15 sense) |
| 6 | PA6 | IO1 |
| 7 | PA7 | IO2 |
| 8 | PD8 | CAN2_ERR_N |
| 9 | PE9 | IO5 |
| 10 | — | free |
| 11 | PE11 | IO6 |
| 12 | — | free |
| 13 | PE13 | IO7 |
| 14 | PE14 | IO8 |
| 15 | PA15 | GPS PPS (fallback only; normally TIM2 capture) |
| 17 (internal) | — | RTC alarm |

Polled (no EXTI): `USB_VBUS_PRESENT` (PD6), `CAN1_ERR_N` (PE0).

### Trade-offs of this remap (on purpose)

- **SWO lost**: PB3 is SPI1_SCK. Use RTT over SWD.
- **TIM1_BKIN no longer protects the low-side outputs**: they're on TIM4/TIM9. The safety relay is the hardware cut.
- **IMU data-ready is not hardware-captured**: EXTI + TIM2 read + ASM330 FIFO timestamps. PB10 (TIM2_CH3) is the fallback.
- **2 encoder inputs** (IO1/IO2, IO5/IO6) instead of 3.
- **Lost peripherals**: I2C1 (PB6–PB9 used), SPI2/SPI3, USART2, UART4/5, I2C3. **Still available**: I2C2 or USART3 (PB10/PB11), DAC2 (PA5), TIM4_CH3/4 (PD14/PD15). PA4 (DAC1) is taken by `V_BAT_MEAS`.

---

## 4. Harness connector — MX23A40NF1 (U1)

2 rows × 20 columns, 2.5 mm pitch. Odd pins are on one row and even pins on the other.

| Pin | Net | Pin | Net |
|---:|---|---:|---|
| 1 | `GND` | 2 | `KL30` |
| 3 | `GND` | 4 | `KL15` |
| 5 | `/RELAY_IN` | 6 | `/LS1` |
| 7 | `/RELAY_OUT` | 8 | `/LS2` |
| 9 | — (free) | 10 | `/LS3` |
| 11 | — (free) | 12 | `/LS4` |
| 13 | `+5V` | 14 | `GND` |
| 15 | `+5V` | 16 | `GND` |
| 17 | `/CAN2_H` | 18 | `/CAN1_L` |
| 19 | `/CAN2_L` | 20 | `/CAN1_H` |
| 21 | `+3.3V` | 22 | `GND` |
| 23 | `+3.3V` | 24 | `GND` |
| 25 | `/AIN1` | 26 | `/AIN2` |
| 27 | `/AIN3` | 28 | `/AIN4` |
| 29 | `/AIN5` | 30 | `/AIN6` |
| 31 | `/AIN7` | 32 | `/AIN8` |
| 33 | `/GPIO1` | 34 | `/GPIO2` |
| 35 | `/GPIO3` | 36 | `/GPIO4` |
| 37 | `/GPIO5` | 38 | `/GPIO6` |
| 39 | `/GPIO7` | 40 | `/GPIO8` |

Notes:
- `KL30` (permanent battery) and `KL15` (ignition) each use **one** contact, and so do `RELAY_IN` and `RELAY_OUT`. Check the MX23A contact current rating against the relay load and the board's supply current. Pins 9 and 11 are free if any of them needs doubling.
- **Pins 13/15 (`+5V`) and 21/23 (`+3.3V`)** are the logic rails, not protected sensor supplies. A harness short on them takes down the ECU's own rail.
- CAN pairs: CAN1 on 20 (H) / 18 (L), CAN2 on 17 (H) / 19 (L).
