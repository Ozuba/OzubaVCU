# euskoelECU — MCU pin assignment and connector pinout

**MCU:** STM32F407VETx (LQFP100), U2 · **HSE:** X1, 16 MHz · **LSE:** U14, 32.768 kHz · **Harness connector:** JAE MX23A40NF1 (40 pins), U1

Pin numbers and alternate functions come from the STM32F407xx datasheet (DS8626, LQFP100 pinout and alternate-function table). The `Net` column uses the hierarchical label names on the MCU sheet (e.g. `INS_SCK`, `RADIO_TX`, `CAN1_TX`). This revision is the **placement-driven remap**: each signal leaves U2 on the side that faces its destination on the PCB.

### Placement this pinout is built for

U2 is rotated 45°, so each side of pins faces a diagonal of the board:

| U2 side | Pins | Faces | Destinations |
|---|---|---|---|
| NE | 76–100 | up-right | SD card, USB, IMU (U4), GPS (U5), safety heartbeat (U21) |
| N corner + NW | 92–100, 1–7 | up / up-left | CAN1 transceiver (U3), low-side drivers (U8–U11), buck PGOOD (U20) |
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
| 37 | PB2 | — (BOOT1) | **Needs a 10 k pull-down (missing in the schematic, pin is marked no-connect).** With BOOT0 pressed, a floating BOOT1 can boot from SRAM instead of the system bootloader |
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

Keep OTG_FS VBUS sensing **disabled** (`vbus_sensing_enable = DISABLE`). The 100 k/100 k divider gives ≈2.5 V, too low for the hardware comparator on PA9.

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
| 63 | PC6 | `RADIO_TX` | USART6_TX → RAK3172 UART1_RX |
| 64 | PC7 | `RADIO_RX` | USART6_RX ← RAK3172 UART1_TX |

The RAK3172 STATUS output drives the radio LED (D4) directly; the MCU doesn't read it.

**Open issue — radio reset:** `RADIO_RST` is not connected to the MCU. The MCU sheet has no label for it, and the RADIO sheet has no `RST` hierarchical label (the root-sheet `RST` pin on the RADIO sheet is unmatched). As drawn, a hung module can only be recovered by a power cycle. Recommended: put `RADIO_RST` back on **PD13** (open-drain, pin 60, next to the UART) and add the `RST` hierarchical label on the RADIO sheet's `NRST` net (R7 / SW3 / U16 pin 22).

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
| 1 | PE2 | `PGOOD` | GPIO input, EXTI2. L7987 PGOOD is open-drain and the net has **no pull-up**: enable the PE2 internal pull-up or add 10 k to `+3.3V` |
| 33 | PC4 | `V_BAT_MEAS` | ADC12_IN14 |
| 34 | PC5 | `KL15_SENSE` | ADC12_IN15 + GPIO in, EXTI5. **Needs a divider from KL15; PC5 isn't 5 V-tolerant** |
| 7 | PC13 | `RTC_WAKE` | RTC alarm output (RTC_AF1), only possible pin, backup domain |

### LEDs

| Pin | Port | Net |
|---:|---|---|
| 56 | PD9 | `STATUS_LED` |
| 57 | PD10 | `HEART_LED` |
| 58 | PD11 | `RADIO_LED`: **orphan**. The root sheet no longer has this pin (D4 is driven by the radio). Remove the label and mark PD11 spare |

### Spare pins

The harness connector has free pins (13, 14, 19, 20, 21, 27). The spares marked ★ are the best candidates to bring out for extra external functions.

| Pin | Port | Best use |
|---:|---|---|
| 29 | PA4 | ★ DAC_OUT1 / ADC12_IN4 (freed: relay-voltage measurement removed) |
| 30 | PA5 | ★ DAC_OUT2 / ADC12_IN5 (analog out or another analog in) |
| 59 | PD12 | GPIO, EXTI12 |
| 60 | PD13 | GPIO (reserved for `RADIO_RST`, see Radio) |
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
| 1 | PE2 | `PGOOD` | GPIO in, EXTI2 |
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
| 29 | PA4 | — | spare (DAC_OUT1 / ADC12_IN4) |
| 30 | PA5 | — | spare (DAC_OUT2 / ADC12_IN5) |
| 31 | PA6 | `IO1` | TIM3_CH1 / ADC12_IN6 |
| 32 | PA7 | `IO2` | TIM3_CH2 / ADC12_IN7 |
| 33 | PC4 | `V_BAT_MEAS` | ADC12_IN14 |
| 34 | PC5 | `KL15_SENSE` | ADC12_IN15 / EXTI5 |
| 35 | PB0 | `IO3` | TIM3_CH3 / ADC12_IN8 |
| 36 | PB1 | `IO4` | TIM3_CH4 / ADC12_IN9 |
| 37 | PB2 | — | BOOT1, pull-down |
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
| 58 | PD11 | `RADIO_LED` (orphan) | → spare |
| 59 | PD12 | — | spare |
| 60 | PD13 | — | reserved for `RADIO_RST` (OD) |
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
| 2 | PE2 | PGOOD |
| 3 | PD3 | SD_DETECT |
| 4 | PD4 | IMU_INT |
| 5 | PC5 | KL15_SENSE |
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
- **Lost peripherals**: I2C1 (PB6–PB9 used), SPI2/SPI3, USART2, UART4/5, I2C3. **Still available**: I2C2 or USART3 (PB10/PB11), DAC2 (PA5), TIM4_CH3/4 (PD14/PD15).

---

## 4. Harness connector — MX23A40NF1 (U1)

2 rows × 20 columns, 2.5 mm pitch. Odd pins are on one row and even pins on the other.

| Pin | Net | Pin | Net |
|---:|---|---:|---|
| 1 | `+BATT` | 2 | `+BATT` |
| 3 | `GND` | 4 | `GND` |
| 5 | `/SAFETY/RELAY_IN` | 6 | `/SAFETY/RELAY_IN` |
| 7 | `/SAFETY/RELAY_OUT` | 8 | `/SAFETY/RELAY_OUT` |
| 9 | `/IO/LS1` | 10 | `/IO/LS2` |
| 11 | `/IO/LS3` | 12 | `/IO/LS4` |
| 13 | — (free) | 14 | — (free) |
| 15 | `/CAN1/CAN+` | 16 | `/CAN1/CAN-` |
| 17 | `/CAN2/CAN+` | 18 | `/CAN2/CAN-` |
| 19 | — (free) | 20 | — (free) |
| 21 | — (free) | 22 | `GND` |
| 23 | `/IO/AIN1` | 24 | `/IO/AIN3` |
| 25 | `/IO/AIN5` | 26 | `/IO/AIN7` |
| 27 | — (free) | 28 | `GND` |
| 29 | `/IO/AIN2` | 30 | `/IO/AIN4` |
| 31 | `/IO/AIN6` | 32 | `/IO/AIN8` |
| 33 | `/IO/GPIO1` | 34 | `/IO/GPIO2` |
| 35 | `/IO/GPIO3` | 36 | `/IO/GPIO4` |
| 37 | `/IO/GPIO5` | 38 | `/IO/GPIO6` |
| 39 | `/IO/GPIO7` | 40 | `/IO/GPIO8` |
