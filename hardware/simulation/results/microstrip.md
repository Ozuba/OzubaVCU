# 50-ohm microstrip width (Hammerstad-Jensen, thickness-corrected)

Stackup: F.Cu 35 um over In1 GND, JLC 7628 prepreg h = 0.2104 mm, er = 4.4, tan_d = 0.02.

- exact width for 50 ohm: **0.3721 mm**
- layout width: **0.37 mm** -> Z0 = 50.16 ohm, eps_eff = 3.186
- F.Cu GND pour clearance: **0.65 mm** (>= 3h, so the line stays a microstrip; the pour + via fence only shield it)

| band | f | loss | guided lambda |
|---|---|---|---|
| LoRa EU868 | 866 MHz | 0.0061 dB/mm | 193.8 mm |
| LoRa US915 | 915 MHz | 0.0063 dB/mm | 183.6 mm |
| GNSS L1/E1/B1/G1 | 1584 MHz | 0.0094 dB/mm | 106.0 mm |

Sensitivity (layout width unless noted):

| case | Z0 |
|---|---|
| nominal | 50.2 ohm |
| er 3.9 | 52.9 ohm |
| er 4.3 | 50.7 ohm |
| h -10 % | 47.1 ohm |
| h +10 % | 53.0 ohm |
| w -20 um (etch) | 51.7 ohm |
| w +20 um | 48.7 ohm |
| t 45 um (plated) | 49.7 ohm |

Solder mask over the line lowers Z0 by roughly 1-2 ohm; it is not included here.
