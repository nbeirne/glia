# widi-module hardware (rev 0.1 draft)

A 6HP eurorack module that pairs over Bluetooth LE with the M-VAVE FM-1 (the
ESP32 is the BLE central) and with an iPhone app (the ESP32 is also a BLE
peripheral), and turns MIDI into control voltages. Configuration is a Wi-Fi
hotspot web page.

Panel: 4 assignable CV/gate outputs (defaults pitch, gate, velocity, CC1),
MIDI IN and MIDI OUT on 3.5 mm TRS Type A, one lit RGB push button.

> **Status:** schematic draft only. Not laid out, built or tested. Footprints
> are suggestions for layout.

## Files

| Path | What |
| --- | --- |
| `kicad/widi-module.kicad_pro` / `.kicad_sch` | KiCad project, root sheet (opens in KiCad 7, 8 and 9) |
| `kicad/power.kicad_sch` | Eurorack power, reverse protection, regulators |
| `kicad/mcu.kicad_sch` | ESP32-S3 module, reset, debug header, USB-C |
| `kicad/dac.kicad_sch` | DAC, reference buffer, output scaling, CV jacks |
| `kicad/midi_ui.kicad_sch` | MIDI in/out and the RGB button |
| `kicad/widi.kicad_sym` | Symbol library for every part used |
| `kicad/bom.csv` | Bill of materials with MPNs and footprints |
| `widi-module-schematic.pdf` | All five sheets as a PDF |
| `tools/gen_schematic.py` | Script that generated rev 0.1. After hand edits in KiCad, the KiCad files win |

Connections are made with net labels on short wire stubs rather than long
wires, so each sheet reads as a set of blocks. Labels with the arrow outline
are global (they cross sheets); plain labels stay within a sheet.

## Block diagram

```mermaid
flowchart LR
  subgraph PWR[Power]
    BUS[Eurorack 10-pin<br/>±12 V] --> RP[Schottky reverse<br/>protection]
    RP --> BUCK[AP63205<br/>buck 5 V]
    USB[USB-C VBUS] --> OR{{diode OR}}
    BUCK --> OR --> LDO[AP2112K<br/>3.3 V]
    RP --> ALDO[L78L05<br/>+5VA analog]
  end
  subgraph MCU[ESP32-S3-WROOM-1]
    BLE((BLE central: FM-1<br/>BLE peripheral: iPhone))
    WIFI((Wi-Fi hotspot<br/>config page))
  end
  USB -- native USB D+/D- --> MCU
  LDO --> MCU
  MCU -- SPI --> DAC[DAC8565<br/>4 x 16-bit, 2.5 V ref]
  ALDO --> DAC
  DAC -- VREF --> BUF[OPA2172<br/>ref buffer]
  DAC --> AMP[OPA4172<br/>x6 gain, -5 V offset]
  BUF --> AMP
  RP -- ±12 V --> AMP
  AMP --> J1[CV1..CV4 jacks<br/>-5 V .. +10 V]
  MIN[MIDI IN TRS] --> OPTO[H11L1 opto] -- UART RX --> MCU
  MCU -- UART TX --> MBUF[74LVC1G17] --> MOUT[MIDI OUT TRS]
  MCU --> LED[RGB LED via 3x 2N7002]
  BTN[Button] --> MCU
```

## Part choices

| Block | Part | Why |
| --- | --- | --- |
| MCU | ESP32-S3-WROOM-1-N8 | Wi-Fi (config hotspot) and BLE 5 with central and peripheral roles at once. Native USB, so no USB-UART chip. The H2 has no Wi-Fi, so it is out |
| DAC | TI DAC8565 | 4 channels, 16-bit, built-in 2.5 V reference, SPI. 16 bits keeps 1V/oct pitch to about 0.3 cent per step. A 12-bit MCP4728 would be cheaper but gives about 3.5 cents per step |
| Output op-amp | TI OPA4172 (quad) | 36 V supply, so it runs straight off ±12 V. Rail-to-rail output reaches +10 V, low offset (±0.2 mV typ) |
| Reference buffer | TI OPA2172 (dual, half spare) | Keeps the offset resistors' load off the DAC's internal reference |
| 5 V buck | Diodes AP63205WU | 3.8 to 32 V in, 2 A, fixed 5 V, SOT-23-6. ESP32 Wi-Fi bursts would cost about 4 W in a linear regulator from 12 V |
| 3.3 V LDO | Diodes AP2112K-3.3 | 600 mA, the usual ESP32 choice, quiet |
| Analog 5 V | ST L78L05 | Separate, quiet supply for the DAC, away from the Wi-Fi switching current |
| Reverse protection | B5819W Schottky in each ±12 V line | Simple and cheap. Costs 0.3 to 0.4 V, which the design tolerates |
| MIDI in | H11L1 opto | Works at 3.3 V (VCC 3 to 15 V), Schmitt output, fast enough for 31.25 kbaud |
| MIDI out | 74LVC1G17 buffer + 10 Ω / 33 Ω | MIDI 1.0 3.3 V electrical spec, keeps the cable away from the ESP32 pin |
| USB | USB-C (GCT USB4105) + USBLC6-2SC6 ESD + 5.1 kΩ CC pull-downs | Flashing and debug through the S3's built-in USB-Serial/JTAG |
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
                ├──[Rg 10k]── GND
                └──[Ro 15k]── VREF_BUF (2.5 V)
```

* Vout = Vdac × (1 + Rf/Rg + Rf/Ro) − 2.5 V × Rf/Ro = **6 × Vdac − 5 V**
* DAC 0 to 2.5 V gives **−5 V to +10 V**: 10 octaves of 1V/oct pitch, ±5 V
  bipolar modulation, and 5 V or 10 V gates from the same circuit, so every
  jack can be assigned to anything.
* 15 V over 65,536 codes is 0.23 mV per step, about 0.27 cent at 1V/oct.
* Rf senses the voltage *after* the 1 kΩ isolation resistor, so the jack
  voltage does not drop into a 100 kΩ input (a resistor outside the loop would
  cost about 1 %, roughly 12 cents per octave). Cf closes a fast inner loop at
  the op-amp output so the stage stays stable with cable capacitance. The 1 kΩ
  also limits current if two outputs are patched together.
* Use 0.1 % resistors for Rg, Ro and Rf. The firmware should still store a
  per-channel offset and scale calibration (two points per jack) in NVS.
* On power-up and reset the DAC sits at zero scale, so all jacks read −5 V
  until the firmware writes 0 V codes. Gates read low; that is harmless.

## Power

| Rail | Source | Loads |
| --- | --- | --- |
| +12V | Bus through D1 | Buck input, op-amps, L78L05 |
| −12V | Bus through D2 | Op-amps |
| +5V | Buck through D3, or USB VBUS through D4 (about 4.6 V) | 3.3 V LDO, RGB LED anode |
| +3V3 | AP2112K | ESP32-S3, DAC I/O, MIDI parts |
| +5VA | L78L05 from +12V | DAC8565 AVDD (internal reference) |

The Schottky OR lets the board run its digital side from USB on the bench
without rack power. The analog outputs need the rack (±12 V). Neither USB nor
the module can back-feed the other.

**Estimated current** (to be measured on the first build): +12 V about 60 mA
typical with BLE only, about 180 mA peaks with the Wi-Fi hotspot on. −12 V
about 10 mA. +5 V rail from the bus: none. Use a 10-pin ribbon (no +5 V bus
needed).

## MIDI

TRS Type A, the same as the FM-1, Arturia, Korg and the MIDI Association
standard:

| Jack | Tip | Ring | Sleeve |
| --- | --- | --- | --- |
| MIDI IN | DIN pin 5 (to opto cathode) | DIN pin 4 (220 Ω to opto anode) | not connected (spec) |
| MIDI OUT | DIN pin 5 (10 Ω from buffer) | DIN pin 4 (33 Ω to +3.3 V) | GND |

Type B gear (some Novation, Make Noise) needs a swap cable.

## ESP32-S3 pin map

| GPIO | Use | Note |
| --- | --- | --- |
| IO0 | Button (active low) | Strapping pin. Holding the button at power-up enters ROM download mode, a handy fallback |
| IO4 / IO5 / IO6 | LED R / G / B (active high to MOSFET gate) | LEDC PWM |
| IO9 | DAC LDAC | Pulse to update all 4 outputs at once |
| IO10 / IO11 / IO12 | DAC SYNC / DIN / SCLK | FSPI IO-MUX pins, DAC accepts up to 50 MHz |
| IO17 / IO18 | MIDI TX / RX | UART1, 31,250 baud |
| IO19 / IO20 | USB D− / D+ | Native USB |
| TXD0 / RXD0 | Debug header J2 | Optional |
| Others | Unused, no-connect | Free for expansion |

## Things to check during layout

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
4. **Button with LED.** SW1 + D6 stand for an illuminated tactile switch with a
   common-anode RGB LED. Confirm the real part's pinout and LED currents; the
   resistors give about 15 mA per colour from 5 V.
5. **Two-board sandwich.** At 6HP the usual build is a jack/button board behind
   the panel and a main board behind it. The sheet split (MIDI & UI, CV jacks
   vs. the rest) maps onto that.
6. **ERC.** Netlist connectivity was checked; run KiCad's ERC (KiCad 8 or 9)
   once the schematic is opened in the GUI.
