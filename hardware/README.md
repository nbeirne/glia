# widi-module hardware (rev 0.3 draft)

A 6HP eurorack module that pairs over Bluetooth LE with the M-VAVE FM-1 (the
ESP32 is the BLE central) and with an iPhone app (the ESP32 is also a BLE
peripheral), and turns MIDI into control voltages. Configuration is a Wi-Fi
hotspot web page.

Panel: 6 assignable CV/gate outputs (defaults pitch, gate, velocity, CC1, CC2,
CC3), MIDI IN and MIDI OUT on 3.5 mm TRS Type A, a push button and an RGB LED.

> **Status:** schematic, main-board layout and front panel done (rev 0.3).
> Not built or tested yet. See [PCB and panel](#pcb-and-panel) and
> [Ordering](#ordering-jlcpcb) below.

![Panel, main board front, main board back](preview.png)

## Files

| Path | What |
| --- | --- |
| `kicad/widi-module.kicad_pro` / `.kicad_sch` | KiCad project, root sheet (opens in KiCad 7, 8 and 9) |
| `kicad/power.kicad_sch` | Eurorack power (works either way round), regulators |
| `kicad/mcu.kicad_sch` | ESP32-S3 module and USB-C |
| `kicad/dac.kicad_sch` | DAC, reference buffer, output scaling, CV jacks |
| `kicad/midi_ui.kicad_sch` | MIDI in/out and the RGB button |
| `kicad/widi.kicad_sym` | Symbol library for every part used |
| `kicad/bom.csv` | Bill of materials with MPNs and footprints |
| `widi-module-schematic.pdf` | All five sheets as a PDF |
| `tools/gen_schematic.py` | Script that generated the schematic. After hand edits in KiCad, the KiCad files win |
| `kicad/widi-module.kicad_pcb` | Main board, 2 layers, 28 x 100 mm |
| `kicad/widi.pretty/` | Thonkiconn PJ398SM / PJ366ST footprints (origin at the socket centre) |
| `kicad/routing/widi-module.ses` | Freerouting session the board's tracks come from |
| `panel/widi-panel.kicad_pcb` | 6HP front panel made as a PCB |
| `fab/main/` | Main board Gerbers + drills, JLCPCB BOM and CPL, hand-solder list |
| `fab/panel/` | Panel Gerbers + drills |
| `tools/build_boards.sh` | Rebuilds both boards and `fab/` (`gen_pcb.py`, `gen_panel.py`, `export_fab.py`) |

Connections are made with net labels on short wire stubs rather than long
wires, so each sheet reads as a set of blocks. Labels with the arrow outline
are global (they cross sheets); plain labels stay within a sheet.

## Block diagram

```mermaid
flowchart LR
  subgraph PWR[Power]
    BUS[Eurorack 10-pin<br/>±12 V] --> RP[4-diode steering<br/>either way round]
    RP --> OR{{diode OR}}
    USB[USB-C VBUS] --> OR
    OR --> LDO[AP63203<br/>buck 3.3 V]
    RP --> ALDO[L78L05<br/>+5VA analog]
  end
  subgraph MCU[ESP32-S3-WROOM-1]
    BLE((BLE central: FM-1<br/>BLE peripheral: iPhone))
    WIFI((Wi-Fi hotspot<br/>config page))
  end
  USB -- native USB D+/D- --> MCU
  LDO --> MCU
  MCU -- SPI 3.3 V --> LS[74HCT125<br/>level shift] -- SPI 5 V --> DAC[DAC8568<br/>8 x 16-bit, 2.5 V ref, 0..5 V]
  ALDO --> DAC
  ALDO --> LS
  DAC -- VREF --> BUF[OPA4172 A<br/>ref buffer]
  DAC --> AMP[OPA4172 + OPA4172 B/C<br/>x3 gain, -5 V offset]
  BUF --> AMP
  RP -- ±12 V --> AMP
  AMP --> J1[CV1..CV6 jacks<br/>-5 V .. +10 V]
  MIN[MIDI IN TRS] --> OPTO[H11L1 opto] -- UART RX --> MCU
  MCU -- UART TX --> MOUT[MIDI OUT TRS]
  MCU --> LED[RGB LED via 3x 2N7002]
  BTN[Button] --> MCU
```

## Part choices

| Block | Part | Why |
| --- | --- | --- |
| MCU | ESP32-S3-WROOM-1-N8 | Wi-Fi (config hotspot) and BLE 5 with central and peripheral roles at once. Native USB, so no USB-UART chip. The H2 has no Wi-Fi, so it is out |
| DAC | TI DAC8568ICPWR | 8 channels (6 used, 2 spare), 16-bit, built-in 2.5 V reference, C grade has a gain of 2 so it outputs 0 to 5 V, SPI. 16 bits keeps 1V/oct pitch to about 0.3 cent per step. Replaces the 4-channel DAC8565 from rev 0.2 |
| Logic level shift | Nexperia 74HCT125PW | The DAC8568 has no separate I/O supply and needs 0.625 x AVDD = 3.1 V for a logic high, too close to 3.3 V. The HCT buffer on +5VA takes 3.3 V in and drives 5 V out. Keep SPI at 20 MHz or below |
| Output op-amp | TI OPA4172 (quad) | 36 V supply, so it runs straight off ±12 V. Rail-to-rail output reaches +10 V, low offset (±0.2 mV typ) |
| Reference buffer + CV5/CV6 | TI OPA4172 (U7) | A: buffers the DAC's 2.5 V reference for the offset resistors. B and C: CV5 and CV6. D: spare |
| 3.3 V buck | Diodes AP63203WU | 3.8 to 32 V in, 2 A, fixed 3.3 V, SOT-23-6. Runs from the rack or from USB (drops to ~100 % duty like an LDO). ESP32 Wi-Fi bursts would cost about 4 W in a linear regulator from 12 V |
| Analog 5 V | ST L78L05 | Separate, quiet supply for the DAC, away from the Wi-Fi switching current |
| Power input | 4 x B5819W Schottky steering | The ribbon works either way round (see Power). Costs 0.3 to 0.4 V, which the design tolerates |
| MIDI in | H11L1 opto | Works at 3.3 V (VCC 3 to 15 V), Schmitt output, fast enough for 31.25 kbaud |
| MIDI out | 10 Ω / 33 Ω straight from the UART pin | MIDI 1.0 3.3 V electrical spec. No buffer chip |
| USB | USB-C (GCT USB4105) + 5.1 kΩ CC pull-downs | Flashing, reset and serial console through the S3's built-in USB-Serial/JTAG, so no reset button or debug header |
| LED | 3 mm RGB LED from +12 V, 3 x 2N7002 low-side, 1.2 kΩ | Enough voltage for blue; GPIO drives the gates directly |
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
| +5VA | L78L05 from +12V | DAC8568 AVDD (internal reference), 74HCT125 |

D5/D6 let the digital side run from USB on the bench without rack power while
keeping VBUS off the analog +12V rail. The analog outputs need the rack.

**Estimated current** (to be measured on the first build): +12 V about 50 mA
typical with BLE only, about 150 mA peaks with the Wi-Fi hotspot on. −12 V
about 10 mA. Bus +5 V: none.

## MIDI

TRS Type A, the same as the FM-1, Arturia, Korg and the MIDI Association
standard:

| Jack | Tip | Ring | Sleeve |
| --- | --- | --- | --- |
| MIDI IN | DIN pin 5 (to opto cathode) | DIN pin 4 (220 Ω to opto anode) | not connected (spec) |
| MIDI OUT | DIN pin 5 (10 Ω from UART TX) | DIN pin 4 (33 Ω to +3.3 V) | GND |

Type B gear (some Novation, Make Noise) needs a swap cable.

## ESP32-S3 pin map

| GPIO | Use | Note |
| --- | --- | --- |
| IO0 | Button (active low, 10k pull-up) | Strapping pin. Holding the button at power-up enters ROM download mode, the fallback if USB flashing ever breaks |
| IO4 / IO5 / IO6 | LED R / G / B (active high to MOSFET gate) | LEDC PWM |
| IO9 | DAC LDAC (through the 74HCT125) | Pulse to update all 6 outputs at once |
| IO10 / IO11 / IO12 | DAC SYNC / DIN / SCLK (through the 74HCT125) | FSPI IO-MUX pins. Run SPI at 20 MHz or less through the buffer |
| IO17 / IO18 | MIDI TX / RX | UART1, 31,250 baud |
| IO19 / IO20 | USB D− / D+ | Native USB |
| Others | Unused, no-connect | Free for expansion |

## PCB and panel

**Stack-up.** One main board parallel to the panel. The jacks, button and LED
sit on the front (panel side). Every SMD part, the ESP32 module and the power
header are on the back, so the factory assembles one side only. 2 layers:
F.Cu is mostly a ground pour with short signal crossings, B.Cu carries the
parts, most signals and a second ground pour. Every SMD ground pad has its own
via to the front pour. Tracks 0.15 mm (0.3 mm for power), 0.13 mm clearance,
0.3 mm vias: all inside JLCPCB's standard 2-layer rules. A 4-layer version
(solid inner ground plane, quieter CV outputs) is in git history (commit
c0aa031) if noise turns out to matter.

**Panel positions** (mm from the panel's top-left corner, shared by both boards):

| Part | x | y |
| --- | --- | --- |
| Button (PAIR) / RGB LED (LINK) | 7.75 / 22.25 | 41.40 |
| MIDI IN / MIDI OUT | 7.75 / 22.25 | 57.18 |
| CV 1 / CV 2 | 7.75 / 22.25 | 72.96 |
| CV 3 / CV 4 | 7.75 / 22.25 | 88.74 |
| CV 5 / CV 6 | 7.75 / 22.25 | 104.52 |

All five rows are evenly spaced, 15.78 mm apart. The top row is as high as it can go: the
ESP32 module covers the back of the board down to y = 37.75 and the button's pins need to
clear its pads. The bottom row stops just above the USB-C shell pins.

Panel: 30.0 x 128.5 mm, four 3.2 x 5.2 mm rail slots at x 7.5 and 22.74,
6.2 mm jack holes, 4.2 mm button hole, 3.2 mm LED hole. White mask, black
silkscreen, ENIG for the gold rings round the jacks, button and LED. The button
and LED sit on the jack columns. The panel has no copper
above the jacks, so it does not shield the antenna.

**Antenna.** The ESP32-S3-WROOM-1 hangs 6.5 mm over the top edge of the main
board (Espressif's preferred placement), with a copper keep-out strip along
that edge. Its antenna ends up behind the blank top of the panel, just under
the top rail. Check range to the FM-1 with the module racked up early on; the
fallback is the WROOM-1U with a u.FL antenna.

**Layout changes from the schematic** (schematic, generator and BOM updated to match):

* **Button and LED are separate.** No RGB-lit tactile switch is stocked at
  LCSC, DigiKey or Mouser (E-Switch LP6 RGB: out of stock, 11 weeks, about $9).
  SW1 is now a plain 6x6 mm, 13 mm tall tactile switch and D8 a 3 mm
  common-anode RGB LED (4 leads, R-A-G-B, 1.27 mm pitch footprint) in its own panel hole labelled LINK. Same circuit.
* **C1/C2 bulk caps** are 10 uF 25 V 1206 ceramics instead of 5 mm electrolytics,
  to fit the 6HP width.
* **R55-R57** are 0805, as the schematic note already asked.

**Rebuilding.** `tools/build_boards.sh` regenerates the board from the
schematic netlist and the committed routing, the panel, and everything in
`fab/`. `--reroute` runs Freerouting 2.0.1 again (2.1.0 loses vias in its
output). A small maze router (`tools/finish_routes.py`) joins the one
connection Freerouting leaves open. After hand edits in KiCad, the KiCad
files win over the scripts.

**Checks done:** KiCad DRC on both boards: no clearance, short, edge or
unconnected errors. Remaining warnings are silkscreen cosmetics (reference
text over pads, which the factory clips) and two ground pads with one
thermal spoke instead of two.

## Ordering (JLCPCB)

JLCPCB is the best fit: it stocks almost every part here at LCSC, does
2-layer boards cheaply and assembles the back side. PCBWay also does full
turnkey (it buys from DigiKey/Mouser etc. and can fit through-hole parts),
which is the route if you want the jacks fitted too, at a higher price and
longer lead time.

**Main board** (`fab/main/`):

1. Upload `widi-module-main-gerbers.zip`: 2 layers, 1.6 mm, any colour.
2. Turn on PCB Assembly, **Standard** PCBA (the ESP32 module needs it),
   assemble **bottom side**.
3. Upload `widi-module-bom-jlcpcb.csv` and `widi-module-cpl-jlcpcb.csv`.
   Check part rotations in the placement preview: KiCad and JLCPCB disagree
   on some packages (SOT-23, SOIC, TSSOP).
4. Fill the blanks in the BOM tool before ordering:
   * R11/R21/R31/R41 15k 0.1 % and R12/R22/R32/R42 30k 0.1 % (0603, 25 ppm):
     pick any 0.1 % 0603 in stock, e.g. RESI PTFR0603B15K0P9 / B30K0P9.
   * L1 3.9 uH SRN4018-3R9M is not at LCSC; SRN4018-4R7M (C780206) works with
     the AP63203 too.
   * J3 USB4105-GF-A (C3020560) showed out of stock at LCSC; USB4105-GF-A-060
     (C3025063) has the same footprint.
5. Stock numbers move daily; the BOM tool shows live stock and flags
   anything missing.

Fees seen (Dec 2026): Standard PCBA setup $25.56 single side, stencil $8.21,
$1.53 feeder fee per extended part, SMT $0.0016 per joint.

**Hand-soldered after assembly** (`widi-module-hand-solder.csv`): the six
Thonkiconn jacks (not sold by LCSC; Thonk, Tayda, Befaco), SW1, D8 and the
2x5 power header (JLCPCB can fit the header as a through-hole part, about
$0.016 per joint). Fit the panel over the jacks before soldering them so the
holes line up, and set the LED height so its dome sits in the panel hole.

**Panel** (`fab/panel/`): upload `widi-module-panel-gerbers.zip`, 2 layers,
1.6 mm, white mask, black silkscreen, ENIG. Choose "specify a location" or
"remove order number" so no order number is printed on the front.

## Layout notes from the schematic stage

1. **Antenna.** A BLE module behind an aluminium panel in a metal case loses a
   lot of range. Put the module's antenna end at the top or bottom edge of the
   PCB, clear of the panel and copper (follow Espressif's keep-out), or switch
   to ESP32-S3-WROOM-1U with a u.FL pigtail and a small antenna. Test range to
   the FM-1 early.
2. **USB-C position.** 6HP is 30 mm wide. Either put the USB-C on the rear PCB
   edge (flash with the module out of the rack) or on the panel. OTA updates
   over Wi-Fi can cover day-to-day updates.
3. **Ground.** One ground net in the schematic. On the PCB, keep the buck's
   switching loop small and away from the DAC, reference and op-amps, and
   return the jack sleeves close to the op-amps.
4. **Button with LED.** SW1 + D8 stand for an illuminated tactile switch with a
   common-anode RGB LED. Confirm the real part's pinout; the 1.2 kΩ resistors
   give about 8 mA per colour from 12 V (use 0805). The LED gates have no
   pull-downs, so it may glow faintly for a moment at power-up.
5. **Two-board sandwich.** At 6HP the usual build is a jack/button board behind
   the panel and a main board behind it. The sheet split (MIDI & UI, CV jacks
   vs. the rest) maps onto that.
6. **ERC.** Netlist connectivity was checked; run KiCad's ERC (KiCad 8 or 9)
   once the schematic is opened in the GUI.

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
