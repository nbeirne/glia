#!/usr/bin/env python3
"""Generate the core board schematic (rev 0.5) into kicad/core/.

The core is the board behind every Glia module: ESP32-S3, power, the DAC with eight output
stages, the ADC with four +-10 V inputs, four gate inputs, MIDI IN, USB (front via the UI board,
rear on the core itself), the LED supply and the two connectors to the outside world:

    exp-bus   shared bus, 2x10. Same pinout on the front socket (UI board, 1.27 mm) and on the
              rear box header (expanders, 2.54 mm ribbon, chained).
    exl-conn  exclusive connector, 2x20 1.27 mm, front, UI board only and optional: every
              single-use pin (jack signals, GP1-4, I2S, front USB).

See the "Core (rev 0.5)" section of hardware/README.md for the pinouts and rules.

    python3 tools/gen_core.py            # writes kicad/core/*.kicad_sch, glia.kicad_sym, bom.csv
"""
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
import gen_schematic as G  # noqa: E402
from gen_schematic import part, R, C, FP  # noqa: E402

G.PROJECT = "core"
G.NS = uuid.UUID("0b7d6a8e-3f0c-4a47-9a4f-5c2b8f1d2e33")
G.ROOT_UUID = G.uid("root")
G.DATE, G.REV = "2026-12-18", "0.5"
G.COMMENT1 = "Glia core: ESP32-S3, 8 CV out, 4 CV in, 4 gate in, MIDI IN, USB, exp-bus + exl-conn"
G.ROOT_TITLE = "Glia core"
G.POWER_NETS = G.POWER_NETS | {"VBUS_R"}

S = {}

# ---- Power -------------------------------------------------------------------------------
S["power"] = dict(title="Power: eurorack in, 3.3 V buck, analog 5 V, LED 5 V", parts=[
    part("J1", "Eurorack_Power_2x5", "Eurorack 10-pin", (50.8, 76.2),
         {"1": "BUS_P1", "2": "BUS_P1", "3": "GND", "4": "GND", "5": "GND", "6": "GND",
          "7": "GND", "8": "GND", "9": "BUS_P10", "10": "BUS_P10"},
         "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical", "2x5 2.54 mm pin header (unshrouded)",
         "Back of the core. Ribbon works either way round: D1-D4 steer the rails"),
    part("D1", "D_Schottky", "B5819W", (106.68, 50.8), {"2": "BUS_P10", "1": "+12V"},
         "Diode_SMD:D_SOD-123", "B5819W", "Normal orientation +12 V path"),
    part("D2", "D_Schottky", "B5819W", (106.68, 58.42), {"2": "BUS_P1", "1": "+12V"},
         "Diode_SMD:D_SOD-123", "B5819W", "Reversed-ribbon +12 V path"),
    part("D3", "D_Schottky", "B5819W", (106.68, 83.82), {"2": "-12V", "1": "BUS_P1"},
         "Diode_SMD:D_SOD-123", "B5819W", "Normal orientation -12 V path"),
    part("D4", "D_Schottky", "B5819W", (106.68, 91.44), {"2": "-12V", "1": "BUS_P10"},
         "Diode_SMD:D_SOD-123", "B5819W", "Reversed-ribbon -12 V path"),
    part("C1", "C_Pol", "10uF 25V", (106.68, 68.58), {"1": "+12V", "2": "GND"}, FP["C1206"], note="Bulk +12 V"),
    part("C2", "C_Pol", "10uF 25V", (106.68, 101.6), {"1": "GND", "2": "-12V"}, FP["C1206"], note="Bulk -12 V"),
    C("C3", "100nF", (106.68, 76.2), "+12V", "GND"),
    C("C4", "100nF", (106.68, 111.76), "GND", "-12V"),
    part("FLG1", "PWR_FLAG", "PWR_FLAG", (137.16, 50.8), {"1": "+12V"}),
    part("FLG2", "PWR_FLAG", "PWR_FLAG", (137.16, 91.44), {"1": "-12V"}),
    part("FLG3", "PWR_FLAG", "PWR_FLAG", (25.4, 116.84), {"1": "GND"}),

    # Buck input: rack +12 V, front USB (via the exl-conn) or rear USB, diode-OR'd. On USB power
    # alone everything digital runs (BLE, MIDI, bus, UI); the CV outputs need the rack's +-12 V.
    part("D5", "D_Schottky", "B5819W", (147.32, 142.24), {"2": "+12V", "1": "VIN_BUCK"},
         "Diode_SMD:D_SOD-123", "B5819W", "Keeps USB off the analog +12 V rail"),
    part("D6", "D_Schottky", "B5819W", (147.32, 152.4), {"2": "VBUS", "1": "VIN_BUCK"},
         "Diode_SMD:D_SOD-123", "B5819W", "Front USB power (UI board), blocks back-feed into the host"),
    part("D13", "D_Schottky", "B5819W", (147.32, 162.56), {"2": "VBUS_R", "1": "VIN_BUCK"},
         "Diode_SMD:D_SOD-123", "B5819W", "Rear USB power, blocks back-feed into the host"),
    C("C5", "10uF 25V", (147.32, 180.34), "VIN_BUCK", "GND", "C1206"),
    part("U1", "AP6320x", "AP63203WU", (205.74, 157.48),
         {"3": "VIN_BUCK", "2": "VIN_BUCK", "4": "GND", "6": "BUCK_BST", "5": "BUCK_SW", "1": "+3V3"},
         "Package_TO_SOT_SMD:TSOT-23-6", "AP63203WU-7", "12 V (or USB 4.7 V) -> 3.3 V, 2 A sync buck"),
    C("C6", "100nF", (254, 142.24), "BUCK_BST", "BUCK_SW"),
    part("L1", "L", "3.9uH", (254, 157.48), {"1": "BUCK_SW", "2": "+3V3"},
         "Inductor_SMD:L_Bourns-SRN4018", "Bourns SRN4018-3R9M", "Isat > 1.5 A"),
    C("C7", "22uF", (254, 172.72), "+3V3", "GND", "C1206"),
    C("C8", "22uF", (254, 182.88), "+3V3", "GND", "C1206"),
    part("FLG4", "PWR_FLAG", "PWR_FLAG", (299.72, 157.48), {"1": "+3V3"}),
    part("FLG5", "PWR_FLAG", "PWR_FLAG", (119.38, 152.4), {"1": "VBUS"}),
    part("FLG6", "PWR_FLAG", "PWR_FLAG", (119.38, 162.56), {"1": "VBUS_R"}),

    # Clean 5 V for the DAC
    part("U3", "L78L05", "L78L05", (205.74, 223.52), {"3": "+12V", "2": "GND", "1": "+5VA"},
         "Package_TO_SOT_SMD:SOT-89-3", "L78L05ACUTR", "Analog 5 V, DAC only"),
    C("C12", "330nF", (147.32, 233.68), "+12V", "GND"),
    C("C13", "10uF", (254, 223.52), "+5VA", "GND", "C0805"),
    C("C14", "100nF", (254, 233.68), "+5VA", "GND"),

    # LED supply for the WS2812 chain on the UI board and expanders (VLED on the exp-bus).
    # Own 5 V buck from VIN_BUCK, so the LEDs also work on USB power alone (~4.4 V then).
    # Design budget 1 A on VLED for the whole chain; firmware caps total brightness to fit.
    part("U14", "AP6320x", "AP63205WU", (330.2, 223.52),
         {"3": "VIN_BUCK", "2": "VIN_BUCK", "4": "GND", "6": "LED_BST", "5": "LED_SW", "1": "VLED"},
         "Package_TO_SOT_SMD:TSOT-23-6", "AP63205WU-7",
         "12 V (or USB) -> 5 V VLED, 2 A sync buck. 1 A budget for all LEDs on the bus"),
    C("C58", "10uF 25V", (299.72, 233.68), "VIN_BUCK", "GND", "C1206"),
    C("C60", "100nF", (365.76, 208.28), "LED_BST", "LED_SW"),
    part("L2", "L", "4.7uH", (365.76, 223.52), {"1": "LED_SW", "2": "VLED"},
         "Inductor_SMD:L_Bourns-SRN4018", "Bourns SRN4018-4R7M (C780206)", "Isat > 1.5 A"),
    C("C59", "22uF", (391.16, 233.68), "VLED", "GND", "C1206"),
    C("C70", "22uF", (391.16, 243.84), "VLED", "GND", "C1206"),
])

# ---- MCU + USB ---------------------------------------------------------------------------
esp_pins = {
    "3": "+3V3", "45": "EN",
    "4": "BOOT", "5": None, "6": None,
    "7": "BUS_IRQ", "8": "LED_DATA", "9": "BUS_CS2", "10": None,
    "11": "I2C_SDA", "12": "I2C_SCL",
    "13": "DAC_LDAC", "14": "DAC_SYNC", "15": "SPI_MOSI", "16": "SPI_SCLK", "17": "SPI_MISO",
    "18": "ADC_CS", "19": "ADC_DRDY", "20": "ADC_SYNC", "25": "ADC_CLKIN",
    "21": "BUS_CS1", "22": "MIDI_RX",
    "23": "USB_D-", "24": "USB_D+",
    "27": "GATE1_N", "28": "GATE2_N", "29": "GATE3_N", "30": "GATE4_N",   # IO47, IO33, IO34, IO48
    "31": "GP1", "32": "GP2", "33": "GP3", "34": "GP4",                   # IO35..IO38
}
for n in [1, 2, 42, 43] + list(range(46, 66)):
    esp_pins[str(n)] = "GND"
# Reserved I2S for an audio codec on the UI board (IO39-42 lose JTAG; USB-JTAG still works). IO2 = data in.
esp_pins.update({"35": "I2S_MCLK_R", "36": "I2S_BCLK_R", "37": "I2S_WS_R", "38": "I2S_DOUT_R", "6": "I2S_DIN"})
for n in ("26", "39", "40", "41", "44"):
    esp_pins[n] = None


def usb_c(ref, pref, at, fp, mpn, note):
    return part(ref, "USB_C_Receptacle_USB2", "USB-C", at,
                {"A4": pref + "VBUS", "B4": pref + "VBUS", "A9": pref + "VBUS", "B9": pref + "VBUS",
                 "A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "S1": "GND",
                 "A5": pref + "CC1", "B5": pref + "CC2", "A6": pref + "D+", "B6": pref + "D+",
                 "A7": pref + "D-", "B7": pref + "D-", "A8": None, "B8": None}, fp, mpn, note)


S["mcu"] = dict(title="MCU: ESP32-S3, BOOT button, front + rear USB-C through a 2:1 USB switch", parts=[
    part("U4", "ESP32-S3-MINI-1", "ESP32-S3-MINI-1-N8", (152.4, 101.6), esp_pins,
         "RF_Module:ESP32-S2-MINI-1", "ESP32-S3-MINI-1-N8",
         "Same land pattern as the S2-MINI-1. Antenna overhangs the core's top edge. "
         "GATEn_N are inverted (low = gate high): enable the internal pull-ups. GP1-4: plain GPIO for the UI board"),
    R("R95", "10k", (63.5, 116.84), "+3V3", "BOOT"),
    # I2S series terminations at the ESP32 (reserved audio link to the UI board over the exl-conn)
    R("R120", "33", (254, 205.74), "I2S_MCLK_R", "I2S_MCLK", note="Reserved I2S: MCLK (IO39)"),
    R("R121", "33", (254, 215.9), "I2S_BCLK_R", "I2S_BCLK", note="Reserved I2S: BCLK (IO40)"),
    R("R122", "33", (254, 226.06), "I2S_WS_R", "I2S_WS", note="Reserved I2S: WS / LRCK (IO41)"),
    R("R123", "33", (254, 236.22), "I2S_DOUT_R", "I2S_DOUT", note="Reserved I2S: data out (IO42). Data in = IO2"),
    part("SW2", "SW_Push", "BOOT", (63.5, 127), {"1": "BOOT", "2": "GND"},
         "Button_Switch_SMD:SW_SPST_PTS810", "C&K PTS810 SJM 250 SMTR LFS",
         "Hold while powering up for ROM download mode (fallback if USB flashing breaks)"),
    C("C15", "22uF", (63.5, 50.8), "+3V3", "GND", "C1206"),
    C("C16", "100nF", (63.5, 60.96), "+3V3", "GND"),
    R("R1", "10k", (63.5, 76.2), "+3V3", "EN"),
    C("C17", "1uF", (63.5, 86.36), "EN", "GND"),

    # Front USB-C lives on the UI board; its lines arrive on the exl-conn. Protection and the CC
    # pull-downs are here so the UI board only carries the socket.
    R("R2", "5.1k", (254, 25.4), "USBF_CC1", "GND", note="Front port UFP Rd"),
    R("R3", "5.1k", (254, 33.02), "USBF_CC2", "GND", note="Front port UFP Rd"),
    part("U13", "USBLC6-2SC6", "USBLC6-2SC6", (254, 50.8),
         {"1": "USBF_D-", "6": "USBF_D-", "3": "USBF_D+", "4": "USBF_D+", "2": "GND", "5": "VBUS"},
         "Package_TO_SOT_SMD:SOT-23-6", "ST USBLC6-2SC6", "Front port ESD"),
    # Rear USB-C on the core itself: flashing, and use outside a eurorack case.
    usb_c("J2", "USBR_", (330.2, 101.6), "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
          "Korean Hroparts TYPE-C-31-M-12 (C165948)", "Back of the core, at the board edge"),
    R("R6", "5.1k", (330.2, 142.24), "USBR_CC1", "GND", note="Rear port UFP Rd"),
    R("R7", "5.1k", (330.2, 149.86), "USBR_CC2", "GND", note="Rear port UFP Rd"),
    part("U16", "USBLC6-2SC6", "USBLC6-2SC6", (330.2, 167.64),
         {"1": "USBR_D-", "6": "USBR_D-", "3": "USBR_D+", "4": "USBR_D+", "2": "GND", "5": "VBUS_R"},
         "Package_TO_SOT_SMD:SOT-23-6", "ST USBLC6-2SC6", "Rear port ESD"),
    # One ESP32 USB, two ports: the front port wins whenever it has VBUS.
    part("U18", "FSUSB42", "FSUSB42MUX", (254, 101.6),
         {"7": "USBR_D+", "6": "USBR_D-", "9": "USBF_D+", "8": "USBF_D-", "2": "USB_SEL", "10": "GND",
          "3": "USB_D+", "4": "USB_D-", "1": "+3V3", "5": "GND"},
         "Package_SO:MSOP-10_3x3mm_P0.5mm", "onsemi FSUSB42MUX (C11355)",
         "SEL low = rear (HSD1), high = front (HSD2)"),
    C("C61", "100nF", (254, 129.54), "+3V3", "GND"),
    R("R4", "100k", (203.2, 25.4), "VBUS", "USB_SEL", note="Front VBUS present -> SEL ~2.5 V = front port"),
    R("R5", "100k", (203.2, 33.02), "USB_SEL", "GND", note="No front VBUS -> rear port"),
])

# ---- DAC + 8 output stages ------------------------------------------------------------------
dac_parts = [
    part("U6", "DAC8568", "DAC8568ICPW", (73.66, 88.9),
         {"3": "+5VA", "2": "DAC5_SYNC", "16": "DAC5_SCLK", "15": "DAC5_DIN", "1": "DAC5_LDAC",
          "9": "+5VA", "14": "GND",
          "4": "DAC_A", "13": "DAC_B", "5": "DAC_C", "12": "DAC_D", "6": "DAC_E", "11": "DAC_F",
          "7": "DAC_G", "10": "DAC_H", "8": "VREF"},
         "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "DAC8568ICPWR",
         "C grade: 0..5 V out from the internal 2.5 V reference, powers up at zero scale. "
         "Firmware must switch the internal reference on (0x08000001). CLR tied high"),
    C("C18", "100nF", (30.48, 50.8), "+5VA", "GND"),
    C("C19", "1uF", (30.48, 60.96), "+5VA", "GND"),
    part("U10", "74HCT125", "74HCT125PW", (124.46, 50.8),
         {"2": "DAC_SYNC", "5": "SPI_SCLK", "9": "SPI_MOSI", "12": "DAC_LDAC",
          "3": "DAC5_SYNC", "6": "DAC5_SCLK", "8": "DAC5_DIN", "11": "DAC5_LDAC",
          "1": "GND", "4": "GND", "10": "GND", "13": "GND", "14": "+5VA", "7": "GND"},
         "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "74HCT125PW,118",
         "Level shift: the DAC8568 logic runs from AVDD = 5 V, the ESP32 drives 3.3 V"),
    C("C20", "100nF", (30.48, 71.12), "+5VA", "GND"),
    part("U7", "OPA4172", "TL074H", (73.66, 172.72),
         {"3": "VREF", "2": "VREF_BUF", "1": "VREF_BUF",
          "5": "DAC_E", "6": "INV_5", "7": "OP_5", "10": "DAC_F", "9": "INV_6", "8": "OP_6",
          "12": "DAC_G", "13": "INV_7", "14": "OP_7", "4": "+12V", "11": "-12V"},
         "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "TL074HIPWR (TI, verify LCSC stock)",
         "A: 2.5 V reference buffer for the output offset. B/C/D: CV5/CV6/CV7"),
    C("C21", "100nF", (30.48, 152.4), "+12V", "GND"),
    C("C22", "100nF", (30.48, 162.56), "GND", "-12V"),
    C("C23", "1uF", (124.46, 205.74), "VREF_BUF", "GND", note="Optional, check stability; fit 0R+1uF"),
    part("U8", "OPA4172", "TL074H", (205.74, 88.9),
         {"3": "DAC_A", "2": "INV_1", "1": "OP_1", "5": "DAC_B", "6": "INV_2", "7": "OP_2",
          "10": "DAC_C", "9": "INV_3", "8": "OP_3", "12": "DAC_D", "13": "INV_4", "14": "OP_4",
          "4": "+12V", "11": "-12V"},
         "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "TL074HIPWR (TI, verify LCSC stock)", "CV1..CV4"),
    C("C24", "100nF", (160.02, 160.02), "+12V", "GND"),
    C("C25", "100nF", (160.02, 170.18), "GND", "-12V"),
    C("C26", "10uF 25V", (160.02, 180.34), "+12V", "GND", "C1206"),
    C("C27", "10uF 25V", (160.02, 190.5), "GND", "-12V", "C1206"),
    part("U17", "OPA2172", "TL072H", (205.74, 236.22),
         {"3": "DAC_H", "2": "INV_8", "1": "OP_8", "5": "GND", "6": "OPB_SPARE", "7": "OPB_SPARE",
          "8": "+12V", "4": "-12V"},
         "Package_SO:VSSOP-8_3.0x3.0mm_P0.65mm", "TL072HIDGKR (TI, verify LCSC stock)", "A: CV8. B: spare, grounded follower"),
    C("C62", "100nF", (160.02, 228.6), "+12V", "GND"),
    C("C63", "100nF", (160.02, 238.76), "GND", "-12V"),
]
# per-channel output stage: Vout = Vdac * (1 + Rf/Ro) - VREF * Rf/Ro = 3 * Vdac - 5 V  (-5 .. +10 V)
CH_R = {1: 10, 2: 20, 3: 30, 4: 40, 5: 60, 6: 70, 7: 100, 8: 110}
CH_CF = {1: 30, 2: 31, 3: 32, 4: 33, 5: 34, 6: 35, 7: 36, 8: 37}
for ch in range(1, 9):
    x = 284.48 if ch <= 4 else 355.6
    y = 25.4 + ((ch - 1) % 4) * 58.42
    r = CH_R[ch]
    dac_parts += [
        part(f"R{r + 1}", "R", "15k 1%", (x, y), {"1": f"INV_{ch}", "2": "VREF_BUF"},
             FP["R0603"], note="Ro, sets -5 V offset"),
        part(f"R{r + 2}", "R", "30k 1%", (x, y + 10.16), {"1": f"INV_{ch}", "2": f"CV{ch}"},
             FP["R0603"], note="Rf, sensed after Riso so the jack voltage is load independent"),
        part(f"C{CH_CF[ch]}", "C", "220pF C0G", (x, y + 20.32), {"1": f"INV_{ch}", "2": f"OP_{ch}"},
             FP["C0603"], note="Cf, inner feedback for stability with Riso"),
        part(f"R{r + 3}", "R", "1k", (x, y + 30.48), {"1": f"OP_{ch}", "2": f"CV{ch}"},
             FP["R0603"], note="Riso, short-circuit / cable capacitance isolation. CVn goes to the exl-conn"),
    ]
S["dac"] = dict(title="CV outputs: 16-bit DAC, reference buffer, 8 x -5..+10 V output stages", parts=dac_parts)

# ---- CV inputs + gate inputs ---------------------------------------------------------------
in_parts = [
    part("U11", "ADS131M04", "ADS131M04IPW", (152.4, 101.6),
         {"3": "AIN_1", "4": "GND", "6": "AIN_2", "5": "GND", "7": "AIN_3", "8": "GND", "10": "AIN_4", "9": "GND",
          "1": "+3V3A", "2": "GND", "12": "ADC_CS", "14": "SPI_SCLK", "16": "SPI_MOSI", "15": "SPI_MISO",
          "13": "ADC_DRDY", "11": "ADC_SYNC", "17": "ADC_CLKIN", "18": "ADC_CAP", "20": "+3V3", "19": "GND"},
         "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", "ADS131M04IPWR",
         "4 simultaneous channels, +-1.2 V input range. CLKIN 8.192 MHz from the ESP32"),
    C("C43", "1uF", (101.6, 63.5), "+3V3A", "GND"),
    C("C44", "100nF", (101.6, 73.66), "+3V3A", "GND"),
    C("C45", "1uF", (101.6, 86.36), "+3V3", "GND"),
    C("C46", "220nF", (101.6, 96.52), "ADC_CAP", "GND"),
    part("U12", "XC6206", "XC6206P332MR", (101.6, 40.64), {"3": "+5VA", "1": "GND", "2": "+3V3A"},
         "Package_TO_SOT_SMD:SOT-23", "XC6206P332MR", "Quiet 3.3 V for the ADC, from the analog 5 V"),
    C("C47", "1uF", (63.5, 40.64), "+5VA", "GND"),
]
for k in range(1, 5):
    y = 25.4 + (k - 1) * 35.56
    in_parts += [
        R(f"R{79 + 2 * k}", "100k", (233.68, y), f"IN{k}", f"AIN_{k}",
          note="+-10 V at the jack -> +-0.91 V at the ADC; 110k input impedance. INn comes from the exl-conn"),
        R(f"R{80 + 2 * k}", "10k", (233.68, y + 10.16), f"AIN_{k}", "GND"),
        C(f"C{49 + k}", "1nF C0G", (233.68, y + 20.32), f"AIN_{k}", "GND", note="Anti-alias, about 17 kHz with the divider"),
    ]
# Gates: 22k + a pre-biased NPN (10k/10k inside). Threshold ~2.5 V, -12..+12 V safe, inverted
# output into an ESP32 pin with its internal pull-up and an interrupt on both edges.
for k, (q, pins) in enumerate((("Q1", ("5", "4", "3", "2", "1", "6")), ("Q2", ("5", "4", "3", "2", "1", "6")))):
    a, b = 2 * k + 1, 2 * k + 2
    in_parts += [
        part(q, "MUN5211DW1", "MUN5211DW1T1G", (330.2, 50.8 + k * 50.8),
             {"5": f"GATE{a}_B", "4": "GND", "3": f"GATE{a}_N", "2": f"GATE{b}_B", "1": "GND", "6": f"GATE{b}_N"},
             "Package_TO_SOT_SMD:SOT-363_SC-70-6", "onsemi MUN5211DW1T1G (C152507)",
             f"Gate {a} and {b}: GATEn from the exl-conn, GATEn_N to the ESP32"),
        R(f"R{95 + a}", "22k", (292.1, 45.72 + k * 50.8), f"GATE{a}", f"GATE{a}_B", note="Gate input series resistor"),
        R(f"R{95 + b}", "22k", (292.1, 55.88 + k * 50.8), f"GATE{b}", f"GATE{b}_B", note="Gate input series resistor"),
    ]
S["inputs"] = dict(title="Inputs: 4 x +-10 V CV into a 24-bit simultaneous ADC, 4 gate inputs", parts=in_parts)

# ---- MIDI IN + LED data --------------------------------------------------------------------
S["midi_led"] = dict(title="MIDI IN opto, LED chain data", parts=[
    R("R50", "220", (86.36, 45.72), "MIDIIN_4", "OPTO_A", note="MIDIIN_4/5 from the exl-conn (ring/tip)"),
    part("D7", "D", "1N4148W", (86.36, 60.96), {"2": "MIDIIN_5", "1": "OPTO_A"},
         "Diode_SMD:D_SOD-123", "1N4148W", "Reverse protection for opto LED"),
    part("U9", "H11L1", "H11L1M", (152.4, 55.88),
         {"1": "OPTO_A", "2": "MIDIIN_5", "3": None, "6": "+3V3", "4": "MIDI_RX", "5": "GND"},
         "Package_DIP:SMDIP-6_W9.53mm", "H11L1SM"),
    R("R51", "1k", (205.74, 45.72), "+3V3", "MIDI_RX", note="Opto output pull-up"),
    C("C40", "100nF", (205.74, 76.2), "+3V3", "GND"),
    # LED chain data: ESP32 3.3 V -> 5 V level (VIH of a WS2812 at 5 V is 3.5 V).
    part("U19", "74AHCT1G125", "74AHCT1G125", (86.36, 132.08),
         {"1": "GND", "2": "LED_DATA", "3": "GND", "4": "LED_DRV", "5": "VLED"},
         "Package_TO_SOT_SMD:SOT-353_SC-70-5", "74AHCT1G125GW (Nexperia)", "3.3 V -> VLED level shift for LED_DIN"),
    C("C71", "100nF", (86.36, 157.48), "VLED", "GND"),
    R("R55", "33", (137.16, 132.08), "LED_DRV", "LED_DIN", note="Series termination for the LED chain"),
    # If the UI board has no LEDs it must link LED_DIN to LED_RET. R56 is the fallback on the core.
    R("R56", "0R DNP", (137.16, 157.48), "LED_DIN", "LED_RET",
      note="DNP. Fit only behind a UI board with no LEDs and no LED_DIN-LED_RET link"),
    R("R57", "100k", (137.16, 177.8), "LED_RET", "GND", note="Holds LED_RET low when nothing drives it"),
])

# ---- Connectors ------------------------------------------------------------------------------
EXP_BUS = {1: "+3V3", 2: "GND", 3: "I2C_SDA", 4: "I2C_SCL", 5: "BUS_IRQ", 6: "GND", 7: "SPI_SCLK", 8: "SPI_MOSI",
           9: "SPI_MISO", 10: "GND", 11: "BUS_CS1", 12: "BUS_CS2", 13: "LED_DIN", 14: "LED_RET", 15: "VLED",
           16: "GND", 17: "+12V", 18: "GND", 19: "GND", 20: "+3V3"}
EXP_REAR = {**EXP_BUS, 13: "LED_RET", 14: None}   # the LED chain hops on: UI board first, then expanders
EXL = {1: "GND", 2: "GND", 3: "CV1", 4: "CV2", 5: "CV3", 6: "CV4", 7: "CV5", 8: "CV6", 9: "CV7", 10: "CV8",
       11: "GND", 12: "GND", 13: "IN1", 14: "IN2", 15: "IN3", 16: "IN4", 17: "GND", 18: "GND",
       19: "GATE1", 20: "GATE2", 21: "GATE3", 22: "GATE4", 23: "MIDIIN_4", 24: "MIDIIN_5",
       25: "GP1", 26: "GP2", 27: "GP3", 28: "GP4", 29: "GND", 30: "I2S_MCLK",
       31: "I2S_BCLK", 32: "I2S_WS", 33: "I2S_DOUT", 34: "I2S_DIN", 35: "GND", 36: "VBUS",
       37: "USBF_D-", 38: "USBF_D+", 39: "USBF_CC1", 40: "USBF_CC2"}
def conn_sym(name, pins, desc):
    """Connector symbol whose pin names are the signals, odd pins left, even pins right."""
    n = max(pins)
    nm = lambda k: (pins[k] or "NC").replace("_", " ") if pins[k] else "NC"
    G.LIB[name] = G.box(name, "J", [(str(k), nm(k), "passive") for k in range(1, n + 1, 2)],
                        [(str(k), nm(k), "passive") for k in range(2, n + 1, 2)], min_w=20.32, desc=desc)
    return name


conn_sym("EXP_BUS_UI", EXP_BUS, "Glia exp-bus, UI side (front of the core), 2x10 1.27 mm")
conn_sym("EXP_BUS_REAR", EXP_REAR, "Glia exp-bus, expander side (back of the core), 2x10 2.54 mm")
conn_sym("EXL_CONN", EXL, "Glia exl-conn (exclusive connector), 2x20 1.27 mm")


def table(title, pins, x, y):
    n = max(pins)
    rows = [f"{title}", "pin  signal              pin  signal"]
    for k in range(1, n + 1, 2):
        rows.append(f"{k:>3}  {(pins[k] or 'NC'):<18}  {k + 1:>3}  {pins[k + 1] or 'NC'}")
    return ("\n".join(rows), x, y, 1.524)


S["conn"] = dict(title="exp-bus (front socket + rear header), exl-conn, standoff", texts=[
    ("exp-bus: shared lines only, same pinout on J20 (UI board) and J22 (expanders). "
     "A module can use the exp-bus alone.\n"
     "exl-conn: exclusive connector, UI board only, optional. Every pin is single-use.\n"
     "LED chain (WS2812, 5 V VLED, 1 A for everything): core -> UI board (in on 13, back on 14) -> expander 1 -> 2 ...\n"
     "A board with no LEDs links its LED in to its LED out. Expanders chain with separate in and out headers.", 25.4, 20.32, 2.0),
    table("exp-bus (J20 front 1.27 mm, J22 rear 2.54 mm)", EXP_BUS, 25.4, 185.42),
    table("exl-conn (J21, 2x20 1.27 mm)", EXL, 228.6, 185.42),
], parts=[
    dict(part("J20", "EXP_BUS_UI", "exp-bus UI", (63.5, 88.9), {str(k): v for k, v in EXP_BUS.items()},
         "Connector_PinSocket_1.27mm:PinSocket_2x10_P1.27mm_Vertical_SMD", "HCTL PM127-2-10-S-4.3 (C3975136)",
         "Front of the core. UI board: HCTL PZ127-2-10-S header, 5.8 mm board-to-board"), labels=True),
    dict(part("J22", "EXP_BUS_REAR", "exp-bus expanders", (170.18, 88.9), {str(k): v for k, v in EXP_REAR.items()},
         "Connector_IDC:IDC-Header_2x10_P2.54mm_Vertical", "2x10 2.54 mm shrouded box header",
         "Back of the core, keyed. Same pinout as J20 except the LED chain: pin 13 carries the UI board's "
         "LED return on to the first expander. Expanders pass the bus on pin for pin, except pin 13: data goes in on pin 13 of their input header and leaves from their last LED on pin 13 of their output header"), labels=True),
    R("R90", "4.7k", (114.3, 132.08), "+3V3", "I2C_SDA"),
    R("R91", "4.7k", (114.3, 139.7), "+3V3", "I2C_SCL"),
    R("R92", "10k", (114.3, 147.32), "+3V3", "BUS_CS1", note="Keeps bus devices deselected at boot"),
    R("R93", "10k", (114.3, 154.94), "+3V3", "BUS_CS2", note="Keeps bus devices deselected at boot"),
    R("R94", "10k", (114.3, 162.56), "+3V3", "BUS_IRQ", note="Shared open-drain interrupt: any board pulls it low"),
    dict(part("J21", "EXL_CONN", "exl-conn", (304.8, 101.6), {str(k): v for k, v in EXL.items()},
         "Connector_PinSocket_1.27mm:PinSocket_2x20_P1.27mm_Vertical_SMD", "HCTL PM127-2-20-S-4.3 (C3975146)",
         "Front of the core, UI board only and optional. Every pin is single-use: jack signals, GP1-4, reserved I2S, front USB"), labels=True),
    part("H1", "MountingHole_Pad", "Standoff", (63.5, 147.32), {"1": "GND"},
         "MountingHole:MountingHole_3.2mm_M3_Pad", "M3 x 6 mm standoff",
         "Fixed position: every UI board bolts to the core here (connectors alone hold weakly)"),
])

G.SHEETS = S
G.ORDER = ["conn", "power", "mcu", "dac", "inputs", "midi_led"]
G.SHEET_NAMES = {"power": "Power", "mcu": "MCU & USB", "dac": "CV outputs", "inputs": "CV + gate inputs",
                 "midi_led": "MIDI & LEDs", "conn": "exp-bus & exl-conn"}
G.ROOT_NOTES = [
    "Glia core rev 0.5: the board behind every Glia module. UI boards plug into its front, expanders into its back.",
    "exp-bus (J20 front 1.27 mm / J22 rear 2.54 mm, 2x10, same pinout): shared lines only: power, I2C, IRQ, SPI + 2 CS, LED chain, VLED, +12V.",
    "exl-conn (J21, 2x20 1.27 mm, front, optional): single-use pins: CV1-8 out, CV1-4 in, gate 1-4 in, MIDI IN, GP1-4, reserved I2S (MCLK, BCLK, WS, DOUT, DIN), front USB.",
    "Rails: +12V/-12V from the rack (4-diode steering), +3V3 buck (rack, front USB or rear USB), +5VA for the DAC, VLED 5 V (own buck, 1 A budget).",
    "CV outputs: Vout = 3 x Vdac - 5 V -> -5 V .. +10 V, 16-bit. Inputs: +-10 V -> +-0.91 V into the ADS131M04.",
]


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "core")
    os.makedirs(out, exist_ok=True)
    # sanity: every net appears at least twice, every ref once
    refs, nets = {}, {}
    for key in G.ORDER:
        for p in S[key]["parts"]:
            if p["ref"] in refs:
                raise SystemExit(f"duplicate ref {p['ref']}")
            refs[p["ref"]] = key
            for n in p["pins"].values():
                if n:
                    nets[n] = nets.get(n, 0) + 1
    single = sorted(n for n, c in nets.items() if c < 2 and n not in G.POWER_NETS)
    if single:
        print("nets with one connection:", single)
    for i, key in enumerate(G.ORDER):
        G.write_sheet(key, out, i + 2)
    G.write_root(out)
    G.write_library(out)
    G.write_bom(out)
    print(f"{len(refs)} parts, {len(nets)} nets -> {os.path.normpath(out)}")


if __name__ == "__main__":
    main()
