# widi-module hardware (rev 0.4 draft, 4HP)

A 4HP eurorack module that pairs over Bluetooth LE with the M-VAVE FM-1 (the
ESP32 is the BLE central) and with an iPhone app (the ESP32 is also a BLE
peripheral), turns MIDI into control voltages and CV back into MIDI.
Configuration is a Wi-Fi hotspot web page or the encoder.

Panel, top to bottom: push encoder with an RGB status LED on each corner, a
USB-C port beside MIDI IN (3.5 mm TRS Type A), input CV1/CV2 (±10 V) and output CV1 to CV6 (−5 to +10 V CV/gate). A 2x9 expander bus on the back takes chained expanders: more inputs and
outputs, a screen, or UI parts.

> **Status:** schematic, both boards and the panel done (rev 0.4). Not built
> or tested yet. The 6HP single-board rev 0.3 is in PR 2 as a fallback.

![Panel, UI board, logic board](preview.png)

## Files

| Path | What |
| --- | --- |
| `kicad/widi-module.kicad_pro` / `.kicad_sch` | KiCad project, root sheet (opens in KiCad 7, 8 and 9) |
| `kicad/power.kicad_sch` | Eurorack power (works either way round), regulators |
| `kicad/mcu.kicad_sch` | ESP32-S3-MINI module, encoder pull-ups, USB-C |
| `kicad/dac.kicad_sch` | DAC, reference buffer, output scaling, output jacks |
| `kicad/inputs.kicad_sch` | ADC, input dividers, input jacks, expander header |
| `kicad/midi_ui.kicad_sch` | MIDI in, encoder, RGB LED |
| `kicad/b2b.kicad_sch` | The two 14-pin board-to-board connectors |
| `kicad/widi.kicad_sym` | Symbol library for every part used |
| `kicad/bom.csv` | Bill of materials with MPNs and footprints |
| `tools/gen_schematic.py` | Script that generated the schematic. After hand edits in KiCad, the KiCad files win |
| `tools/layout.py` | Panel geometry shared by the panel and both boards |
| `kicad/widi-ui.kicad_pcb` | UI board, 2 layers, 18.8 x 101.3 mm |
| `kicad/widi-logic.kicad_pcb` | Logic board, 4 layers, 18.8 x 103 mm |
| `kicad/widi.pretty/` | Thonkiconn PJ398SM / PJ366ST, 3 mm RGB LED and vertical USB-C footprints |
| `kicad/routing/` | Freerouting sessions the boards' tracks come from |
| `panel/widi-panel.kicad_pcb` | 4HP front panel made as a PCB |
| `fab/logic/` | Logic board Gerbers + drills, JLCPCB BOM and CPL, hand-solder list |
| `fab/ui/` | UI board Gerbers + drills, parts list |
| `fab/panel/` | Panel Gerbers + drills |
| `tools/build_boards.sh` | Rebuilds both boards, the panel and `fab/` (`gen_pcb.py`, `gen_panel.py`, `export_fab.py`) |

Connections are made with net labels on short wire stubs rather than long
wires, so each sheet reads as a set of blocks. Labels with the arrow outline
are global (they cross sheets); plain labels stay within a sheet.

## Block diagram

```mermaid
flowchart LR
  subgraph PWR[Power]
    BUS[Eurorack 10-pin<br/>±12 V] --> RP[4-diode steering<br/>either way round]
    RP --> OR{{diode OR}}
    USB[USB-C VBUS<br/>front panel] --> OR
    OR --> BUCK[AP63203<br/>buck 3.3 V]
    RP --> ALDO[L78L05<br/>+5VA analog]
    ALDO --> ADCLDO[XC6206<br/>+3V3A]
  end
  subgraph MCU[ESP32-S3-MINI-1]
    BLE((BLE central: FM-1<br/>BLE peripheral: iPhone))
    WIFI((Wi-Fi hotspot<br/>config page))
  end
  USB -- native USB D+/D- --> MCU
  BUCK --> MCU
  MCU -- SPI 3.3 V --> LS[74HCT125<br/>level shift] -- SPI 5 V --> DAC[DAC8568<br/>8 x 16-bit, 2.5 V ref, 0..5 V]
  ALDO --> DAC
  DAC --> AMP[2 x OPA4172<br/>x3 gain, -5 V offset]
  RP -- ±12 V --> AMP
  AMP --> OUTS[OUT CV1..CV6<br/>-5 V .. +10 V]
  INS[IN CV1, CV2<br/>±10 V] --> DIV[100k/10k] --> ADC[ADS131M04<br/>24-bit] -- SPI --> MCU
  ADCLDO --> ADC
  EXP[Expander header<br/>SPI, I2C, ADC ch 3/4] --- MCU
  MIN[MIDI IN TRS] --> OPTO[H11L1 opto] -- UART RX --> MCU
  MCU --> LED[4 x WS2812B-2020<br/>status LEDs]
  ENC[Push encoder] --> MCU
```

## Part choices

| Block | Part | Why |
| --- | --- | --- |
| MCU | ESP32-S3-MINI-1-N8 | Wi-Fi (config hotspot) and BLE 5 with central and peripheral roles at once. Native USB, so no USB-UART chip. The MINI (15.4 x 20.5 mm) is the only S3 module that fits a 4HP board. The H2 has no Wi-Fi, so it is out |
| DAC | TI DAC8568ICPWR | 8 channels (6 used, 2 spare), 16-bit, built-in 2.5 V reference, C grade has a gain of 2 so it outputs 0 to 5 V, SPI. 16 bits keeps 1V/oct pitch to about 0.3 cent per step. Replaces the 4-channel DAC8565 from rev 0.2 |
| Logic level shift | Nexperia 74HCT125PW | The DAC8568 has no separate I/O supply and needs 0.625 x AVDD = 3.1 V for a logic high, too close to 3.3 V. The HCT buffer on +5VA takes 3.3 V in and drives 5 V out. Keep SPI at 20 MHz or below |
| Output op-amp | TI OPA4172 (quad) | 36 V supply, so it runs straight off ±12 V. Rail-to-rail output reaches +10 V, low offset (±0.2 mV typ) |
| Reference buffer + CV5/CV6 | TI OPA4172 (U7) | A: buffers the DAC's 2.5 V reference for the offset resistors. B and C: CV5 and CV6. D: spare |
| 3.3 V buck | Diodes AP63203WU | 3.8 to 32 V in, 2 A, fixed 3.3 V, SOT-23-6. Runs from the rack or from USB (drops to ~100 % duty like an LDO). ESP32 Wi-Fi bursts would cost about 4 W in a linear regulator from 12 V |
| Analog 5 V | ST L78L05 | Separate, quiet supply for the DAC, away from the Wi-Fi switching current |
| Power input | 4 x B5819W Schottky steering | The ribbon works either way round (see Power). Costs 0.3 to 0.4 V, which the design tolerates |
| MIDI in | H11L1 opto | Works at 3.3 V (VCC 3 to 15 V), Schmitt output, fast enough for 31.25 kbaud |
| USB | Vertical USB-C on the front panel (SHOU HAN TYPE-C 16PLC-H10.0) + 5.1 kΩ CC pull-downs + USBLC6-2SC6 ESD | Flashing, console, and USB MIDI / audio class device from the S3's native USB. Front-panel port, so it gets ESD protection |
| Status LEDs | 4 x WS2812B-2020 addressable RGB on the encoder's corners, under 3 mm light pipes | One data pin (IO4, 33 Ω). Own L78L05 + 1N4148W (~4.3 V) on the UI board so 3.3 V data is a valid high. 100 mA regulator: firmware caps total brightness |
| CV inputs | TI ADS131M04 + 100k/10k dividers | 24-bit, 4 simultaneous channels (2 on the panel, 2 for the expander), ±1.2 V range. ±10 V in reads ±0.91 V, 110 kΩ input impedance, 1 nF C0G anti-alias. Clocked by the ESP32 (8.192 MHz, or 6.144 MHz for 48 kSPS) |
| ADC supply | Torex XC6206P332MR | Quiet 3.3 V for the ADC's analog side, from the analog 5 V |
| Encoder | Alps EC11E with push switch, read by a TI TCA9534 I2C GPIO expander on the CTRL board | Rotate for settings and pairing. The CTRL board is an expander like any other: encoder changes pull the shared EXP_IRQ line, the ESP32 reads the TCA9534 (0x20) over I2C |
| Jacks | Thonkiconn PJ398SM (mono) and PJ366ST (stereo) | Eurorack standard |

## Output stage

Each channel is a non-inverting amplifier whose ground leg is split between
GND and the buffered 2.5 V reference:

```
                     ┌──────────┐
   DAC_x ────────────┤+         │
                     │  OPA4172 ├──OP_x──┬──[Riso 1k]──┬──► CVx jack
              INV_x ─┤-         │        │             │
                │    └──────────┘        │             │
                ├────────[Cf 220p]───────┘             │
                ├────────[Rf 30k]──────────────────────┘
                └──[Ro 15k]── VREF_BUF (2.5 V)
```

* Vout = Vdac × (1 + Rf/Ro) − 2.5 V × Rf/Ro = **3 × Vdac − 5 V**
* DAC 0 to 5 V gives **−5 V to +10 V**: 10 octaves of 1V/oct pitch, ±5 V
  bipolar modulation, and 5 V or 10 V gates from the same circuit, so every
  jack can be assigned to anything.
* 15 V over 65,536 codes is 0.23 mV per step, about 0.27 cent at 1V/oct.
* Rf senses the voltage *after* the 1 kΩ isolation resistor, so the jack
  voltage does not drop into a 100 kΩ input (a resistor outside the loop would
  cost about 1 %, roughly 12 cents per octave). Cf closes a fast inner loop at
  the op-amp output so the stage stays stable with cable capacitance. The 1 kΩ
  also limits current if two outputs are patched together.
* The DAC's top code is limited by its 5 V supply: an L78L05 that comes out
  at 4.9 V caps the jack at about +9.7 V. The firmware calibration sees this.
* Use 0.1 % resistors for Ro and Rf. The firmware should still store a
  per-channel offset and scale calibration (two points per jack) in NVS.
* On power-up and reset the DAC sits at zero scale, so all jacks read −5 V
  until the firmware writes 0 V codes. Gates read low; that is harmless.
* The DAC8568's internal reference is off at power-up: the firmware must send
  `0x08000001` once before writing any channel.

## Power

**Either way round.** On a 10-pin eurorack header the six middle pins are
all GND, so flipping the ribbon only swaps the two outer pairs (+12 V and
−12 V). Four Schottky diodes steer them: +12V is fed from whichever outer pin
is positive (D1, D2) and −12V from whichever is negative (D3, D4). In the
right orientation D1 and D3 conduct; flipped, D2 and D4 do. The idle pair
sees 24 V reverse, well inside the B5819W's 40 V. This costs two diodes over
plain reverse protection and the module just works with the ribbon either way.

It only holds for a **10-pin** cable. A 16-pin cable plugged in backwards puts
the bus +5 V and CV/gate lines on pins this board ignores, so it is safe here
too, but other modules on the same bus will not be so lucky.

| Rail | Source | Loads |
| --- | --- | --- |
| +12V | Bus through D1/D2 | Op-amps, L78L05, LED, buck (through D5) |
| −12V | Bus through D3/D4 | Op-amps |
| +3V3 | AP63203 buck from +12V (D5) or USB VBUS (D6) | ESP32-S3, DAC I/O, MIDI parts |
| +5VA | L78L05 from +12V | DAC8568 AVDD (internal reference), 74HCT125, ADC LDO |
| +3V3A | XC6206 from +5VA | ADS131M04 AVDD |

D5/D6 let the digital side run from USB on the bench without rack power while
keeping VBUS off the analog +12V rail. The analog outputs need the rack.

**Estimated current** (to be measured on the first build): +12 V about 50 mA
typical with BLE only, about 150 mA peaks with the Wi-Fi hotspot on. −12 V
about 10 mA. Bus +5 V: none.

## CV inputs

Each input is a 100 kΩ / 10 kΩ divider into one ADS131M04 channel, with a
1 nF C0G cap to ground (about 17 kHz corner with the divider). ±10 V at the
jack reads ±0.91 V at the ADC, inside its ±1.2 V range, so ±13 V is the
clipping point. Input impedance is 110 kΩ. The ADC's negative inputs are
grounded, so this is single-ended.

Channels 3 and 4 have only the 10 kΩ and 1 nF on the logic board. They go to
the expander header, where the expander adds the 100 kΩ and its jacks.

The ESP32 clocks the ADC on IO21 (LEDC or I2S MCLK): 8.192 MHz gives 32 kSPS
per channel at the default oversampling, 6.144 MHz with OSR 64 gives 48 kSPS
for USB audio use. DRDY on IO15 tells the firmware a sample set is ready.

## Expander bus

J22, a 2x9 2.54 mm header on the back of the logic board. Expanders (more
inputs or outputs, a screen, knobs, sliders, encoders, LEDs) plug in with a
short ribbon and **chain**: each expander has a bus-in and a bus-out header
wired straight through, so every line below reaches every expander. Expanders
take ±12 V from their own bus ribbon; this header carries 3.3 V for logic only.

| Pin | Signal | Pin | Signal |
| --- | --- | --- | --- |
| 1 | +3V3 | 2 | GND |
| 3 | SPI SCLK | 4 | SPI MOSI |
| 5 | SPI MISO | 6 | GND |
| 7 | EXP_CS (10k pull-up) | 8 | EXP_CS2 (10k pull-up) |
| 9 | I2C SDA (4.7k pull-up) | 10 | I2C SCL (4.7k pull-up) |
| 11 | EXP_IRQ (shared open-drain, 10k pull-up) | 12 | EXP_GPIO |
| 13 | LED chain (after the 4th corner LED) | 14 | DAC G (CV7, 0..5 V, unbuffered) |
| 15 | DAC H (CV8, 0..5 V, unbuffered) | 16 | GND |
| 17 | ADC channel 3 (CV3 in) | 18 | ADC channel 4 (CV4 in) |

* **I2C is the main bus.** UI expanders use I2C parts (GPIO expanders for
  buttons and encoders, an ADC for pots and sliders, LED drivers, small OLEDs)
  or a small microcontroller acting as an I2C target. Any number can chain as
  long as their addresses differ. Any expander can pull EXP_IRQ low to ask the
  ESP32 to poll.
* **SPI** with two chip selects is for fast parts: a colour screen, an extra
  DAC or ADC.
* **Outputs:** DAC channels G and H give CV7/CV8; an outputs expander adds the
  same ×3, −5 V op-amp stage as the main board (VREF_BUF is not on the header,
  so it needs its own 2.5 V reference) and two jacks.
* **Inputs:** ADC channels 3 and 4 already have their 10 kΩ and 1 nF on the
  logic board; an inputs expander adds the 100 kΩ series resistors and jacks.
* **LEDs:** the WS2812B chain continues on pin 13 at about 4.3 V logic, so
  expander LEDs (powered from the expander's own 5 V) just extend it.

## MIDI

MIDI IN on TRS Type A, the same as the FM-1, Arturia, Korg and the MIDI
Association standard: Tip = DIN pin 5 (to the opto cathode), Ring = DIN pin 4
(220 Ω to the opto anode), Sleeve not connected (spec). Type B gear (some
Novation, Make Noise) needs a swap cable. There is no MIDI OUT jack: wired
MIDI out can come back on the expander, and BLE and USB MIDI go both ways.

## ESP32-S3 pin map

| GPIO | Use | Note |
| --- | --- | --- |
| IO0 | BOOT button on the logic board (10k pull-up) | Strapping pin. Hold it at power-up for ROM download mode, the fallback if USB flashing ever breaks |
| IO3 | EXP_IRQ | Expander interrupt |
| IO5 / IO6 | EXP_CS2 / EXP_GPIO | Expander bus |
| IO4 | Status LED data (WS2812B chain) | RMT peripheral |
| IO7 / IO8 | I2C SDA / SCL | Expander |
| IO9 | DAC LDAC (through the 74HCT125) | Pulse to update all outputs at once |
| IO10 | DAC SYNC (through the 74HCT125) | |
| IO11 / IO12 / IO13 | SPI MOSI / SCLK / MISO | Shared by DAC, ADC and expander. 20 MHz or less through the level shifter |
| IO14 / IO15 / IO16 | ADC CS / DRDY / SYNC-RESET | |
| IO17 | EXP_CS | Expander chip select (was MIDI TX) |
| IO18 | MIDI RX | UART1, 31,250 baud |
| IO19 / IO20 | USB D− / D+ | Native USB, through the board-to-board header to the front USB-C |
| IO21 | ADC CLKIN | 8.192 or 6.144 MHz |
| Others | Unused, no-connect | |

## Boards and panel

**Core and expanders.** The logic board is the core: ESP32-S3, DAC, ADC, MIDI
input, power, USB and the expander bus. The CTRL board (the panel's UI board)
is logically the first expander: its encoder sits on an I2C GPIO expander that
raises the shared EXP_IRQ line, and its four LEDs are the start of the shared
LED chain. Only the analog and fixed-function lines (CV jacks, MIDI, USB) run
straight through its board-to-board header. A different front panel, a screen
or a knob expander uses the same I2C, interrupt and LED-chain lines.

**Two boards.** The **UI board** sits right behind the panel and carries the
jacks, encoder, four status LEDs and USB-C on its front, and two 1x14 SMD pin
headers, the USB CC resistors, the ESD chip, the LED regulator and the encoder's
TCA9534 on its back. The **logic board** sits behind
it; two 1x14 sockets on its front take the UI board's headers (about 11 mm
between the boards). Pin 1 of the upper header is +12 V, then GND,
+3V3, I2C SDA/SCL, EXP_IRQ, LED chain in and out, MIDI IN, USB D−/D+. The lower header carries the two CV inputs, VBUS
and the six CV outputs, with grounds between the groups (`kicad/b2b.kicad_sch`).

* **UI board:** 2 layers, 18.8 x 101.3 mm. No SMT assembly needed: everything
  is hand-soldered (`fab/ui/widi-module-ui-parts.csv`).
* **Logic board:** 4 layers (In1 solid ground, In2 signals), parts on both
  sides, 18.8 x 103 mm. Front: DAC, level shifter, ADC and its LDO, both
  op-amps and the output networks. Back: ESP32-S3-MINI, MIDI opto, buck, analog
  5 V, LED drivers, the bus power header and the expander header. Every SMD
  ground pad has its own via to the In1 plane. Tracks 0.15 mm (0.3 mm power),
  0.13 mm clearance, 0.3 mm vias.

**Panel positions** (mm from the panel's top-left corner, from `tools/layout.py`):

| Part | x | y |
| --- | --- | --- |
| Encoder | 10.0 | 26 |
| 4 status LEDs | 3.0 / 17.0 | 19 / 33 |
| USB-C / MIDI IN | 5.0 / 15.0 | 46.8 |
| IN CV1 / CV2 | 5.0 / 15.0 | 64 |
| OUT CV1 / CV2 | 5.0 / 15.0 | 80 |
| OUT CV3 / CV4 | 5.0 / 15.0 | 96 |
| OUT CV5 / CV6 | 5.0 / 15.0 | 112 |

Jack rows are 16 mm apart. USB-C and MIDI IN sit in a band of thin diagonal
silkscreen stripes (clear around the labels and rings), with equal space above
the labels and below the USB-C slot.

Panel: 20.0 x 128.5 mm, one 3.2 x 5.2 mm rail slot top and bottom at x 7.5,
7.2 mm encoder hole, four 3.2 mm LED holes, 6.2 mm jack holes, a 3.8 x 9.4 mm
rounded slot for the USB-C plug. White mask, black silkscreen, ENIG for the
gold rings. Two sections, each with a solid rule on top and its name (IN, OUT) knocked out of a
black tab: IN holds USB, MIDI and input jacks CV1/CV2, OUT holds output jacks CV1 to CV6.

**Antenna.** The ESP32-S3-MINI sits on the back of the logic board with its
antenna section hanging 4.5 mm over the board's top edge, under the top rail,
behind the blank top of the panel and above the UI board. Check range to the
FM-1 with the module racked up early on.

**Heights.** The USB-C receptacle is 10 mm tall, which puts its mouth right
behind the panel with Thonkiconn jacks. The encoder needs a 20 mm shaft.
Solder the jacks, encoder and USB-C with the panel fitted so everything lines
up.

**Rebuilding.** `tools/build_boards.sh` regenerates both boards from the
schematic netlist and the committed routing, the panel, and everything in
`fab/`. `--reroute` runs Freerouting 2.0.1 again (2.1.0 loses vias in its
output). A small maze router (`tools/finish_routes.py`) joins anything
Freerouting leaves open. After hand edits in KiCad, the KiCad files win over
the scripts.

**Checks done:** KiCad DRC on both boards: no clearance, short, edge or
unconnected errors. Remaining items are silkscreen cosmetics and three
courtyard overlaps that are fine physically: the two end-to-end 14-pin headers
(and sockets), the encoder's generous courtyard against the LED, and the ESD
chip tucked between the UI header's legs.

## Ordering (JLCPCB)

**Logic board** (`fab/logic/`):

1. Upload `widi-module-logic-gerbers.zip`: 4 layers, 1.6 mm, any colour.
2. Turn on PCB Assembly, **Standard** PCBA, assemble **both sides**.
3. Upload `widi-module-logic-bom-jlcpcb.csv` and
   `widi-module-logic-cpl-jlcpcb.csv`. Check part rotations in the placement
   preview: KiCad and JLCPCB disagree on some packages (SOT-23, SOIC, TSSOP).
4. Fill the blanks in the BOM tool by MPN before ordering:
   * 15k / 30k 0.1 % 0603 (output gain): e.g. RESI PTFR0603B15K0P9 / B30K0P9.
   * 220 pF and 1 nF C0G 0603: Samsung CL10C221JB8NNNC / CL10C102JB8NNNC.
   * L1 3.9 uH SRN4018-3R9M is not at LCSC; SRN4018-4R7M (C780206) works too.
5. Hand-solder the through-hole parts afterwards
   (`widi-module-logic-hand-solder.csv`): the two 1x14 sockets, the 2x5 power
   header and, only if you use the expander, the 2x9 expander header.

**UI board** (`fab/ui/`): upload `widi-module-ui-gerbers.zip`, 2 layers,
1.6 mm, bare board. Hand-solder the parts in `widi-module-ui-parts.csv`:
the SMD parts on the back first (headers, CC resistors, ESD chip), then the
jacks, encoder, LED and USB-C with the panel fitted.

**Panel** (`fab/panel/`): upload `widi-module-panel-gerbers.zip`, 2 layers,
1.6 mm, white mask, black silkscreen, ENIG. Choose "specify a location" or
"remove order number" so no order number is printed on the front.

## Rev 0.2 simplifications (from review)

Removed 16 parts and added 2 diodes (98 to 84 parts) without changing what the module does:

* 5 V buck + 3.3 V LDO replaced by one 3.3 V buck (removes AP2112K and 3 caps,
  plus the 5 V OR diode).
* Reverse-protection diodes became 4-diode steering, so the ribbon works
  either way round (+2 diodes).
* No USB ESD chip (USB is a bench-only port), no reset button, no debug header
  (native USB does flashing, reset and console).
* MIDI out driven straight from the UART pin (no buffer chip and its cap).
* No button debounce cap (firmware debounces), no MOSFET gate resistors or
  pull-downs; the LED now runs from +12 V so blue gets enough voltage.

Kept on purpose: the 16-bit DAC (pitch accuracy), the in-loop output
resistor (accurate voltage into any load), the separate analog 5 V for the
DAC (keeps Wi-Fi noise off the pitch CV), the opto-isolated MIDI input (MIDI
spec, avoids ground loops) and the −5 to +10 V bipolar range.
