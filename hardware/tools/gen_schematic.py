#!/usr/bin/env python3
"""Generate the first revision of the widi-module KiCad schematic.

This script wrote the initial hardware/kicad/*.kicad_sch files and the
widi.kicad_sym symbol library. Once the schematic is edited by hand in KiCad,
treat the KiCad files as the source of truth and stop re-running this.

Every part pin gets a short wire stub ending in a net label (or a power
symbol), so connectivity is defined entirely by net names in PARTS below.
"""
import math
import os
import sys
import uuid

PROJECT = "widi-module"
NS = uuid.UUID("6f1c2b0e-8a52-4c1e-9d0a-7e7a1c0e2b11")
G = 2.54


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def fnt(size=1.27, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " hide" if hide else ""
    return f"(effects (font (size {size} {size})){j}{h})"


# ---------------------------------------------------------------------------
# Symbol library
# ---------------------------------------------------------------------------

class Sym:
    def __init__(self, name, ref, graphics, pins, power=False,
                 hide_pin_names=False, hide_pin_numbers=False,
                 ref_at=(0, 3.81), val_at=(0, -3.81), desc=""):
        self.name = name
        self.ref = ref
        self.graphics = graphics
        self.pins = pins  # list of dict(num,name,type,x,y,angle,length,hide)
        self.power = power
        self.hide_pin_names = hide_pin_names
        self.hide_pin_numbers = hide_pin_numbers
        self.ref_at = ref_at
        self.val_at = val_at
        self.desc = desc

    def pin(self, num):
        for p in self.pins:
            if p["num"] == num:
                return p
        raise KeyError(f"{self.name} has no pin {num}")

    def sexpr(self, lib_prefix=True):
        nm = f"widi:{self.name}" if lib_prefix else self.name
        out = [f"(symbol {q(nm)}"]
        if self.power:
            out.append(" (power)")
        if self.hide_pin_numbers:
            out.append(" (pin_numbers hide)")
        if self.hide_pin_names:
            out.append(" (pin_names (offset 0) hide)")
        else:
            out.append(" (pin_names (offset 0.762))")
        out.append(" (in_bom {}) (on_board {})\n".format(
            "no" if self.power else "yes", "no" if self.power else "yes"))
        rx, ry = self.ref_at
        vx, vy = self.val_at
        out.append(f'  (property "Reference" {q(self.ref)} (at {rx} {ry} 0) {fnt(hide=self.power)})\n')
        out.append(f'  (property "Value" {q(self.name)} (at {vx} {vy} 0) {fnt()})\n')
        out.append(f'  (property "Footprint" "" (at 0 0 0) {fnt(hide=True)})\n')
        out.append(f'  (property "Datasheet" "" (at 0 0 0) {fnt(hide=True)})\n')
        if self.desc:
            out.append(f'  (property "ki_description" {q(self.desc)} (at 0 0 0) {fnt(hide=True)})\n')
        out.append(f'  (symbol {q(self.name + "_0_1")}\n')
        for g in self.graphics:
            out.append("   " + g + "\n")
        out.append("  )\n")
        out.append(f'  (symbol {q(self.name + "_1_1")}\n')
        for p in self.pins:
            hide = " hide" if p.get("hide") else ""
            out.append(
                f'   (pin {p["type"]} line (at {p["x"]} {p["y"]} {p["angle"]}) (length {p["length"]}){hide}'
                f' (name {q(p["name"])} {fnt()}) (number {q(p["num"])} {fnt()}))\n')
        out.append("  )\n")
        out.append(" )")
        return "".join(out)


STROKE = "(stroke (width 0.254) (type default))"
THIN = "(stroke (width 0) (type default))"
NOFILL = "(fill (type none))"
BGFILL = "(fill (type background))"
OUTFILL = "(fill (type outline))"


def rect(x1, y1, x2, y2, fill=BGFILL):
    return f"(rectangle (start {x1} {y1}) (end {x2} {y2}) {STROKE} {fill})"


def poly(pts, fill=NOFILL):
    p = " ".join(f"(xy {x} {y})" for x, y in pts)
    return f"(polyline (pts {p}) {STROKE} {fill})"


def circle(x, y, r, fill=NOFILL):
    return f"(circle (center {x} {y}) (radius {r}) {STROKE} {fill})"


def arc(s, m, e):
    return f"(arc (start {s[0]} {s[1]}) (mid {m[0]} {m[1]}) (end {e[0]} {e[1]}) {STROKE} {NOFILL})"


def text(t, x, y):
    return f"(text {q(t)} (at {x} {y} 0) {fnt()})"


def P(num, name, typ, x, y, angle, length=G, hide=False):
    return dict(num=str(num), name=name, type=typ, x=x, y=y, angle=angle, length=length, hide=hide)


def two_pin(name, ref, graphics, t1="passive", t2="passive", n1="1", n2="2", desc=""):
    """Horizontal two-pin part, pin n1 on the left, n2 on the right."""
    return Sym(name, ref, graphics,
               [P(n1, "~", t1, -5.08, 0, 0), P(n2, "~", t2, 5.08, 0, 180)],
               hide_pin_names=True, hide_pin_numbers=True,
               ref_at=(0, 2.54), val_at=(0, -2.54), desc=desc)


def box(name, ref, left, right, min_w=15.24, desc=""):
    """Generic IC box. left/right: list of (num, name, type) or None for a gap."""
    def maxlen(side):
        return max([len(p[1]) for p in side if p] + [0])
    w = max(min_w, (maxlen(left) + maxlen(right)) * 1.27 + 6)
    w = math.ceil(w / 5.08) * 5.08
    hw = round(w / 2, 2)
    n = max(len(left), len(right))
    top = math.ceil((n - 1) / 2) * G
    pins = []
    for i, p in enumerate(left):
        if p:
            pins.append(P(p[0], p[1], p[2], -hw - G, round(top - i * G, 2), 0))
    for i, p in enumerate(right):
        if p:
            pins.append(P(p[0], p[1], p[2], hw + G, round(top - i * G, 2), 180))
    bottom = round(top - (n - 1) * G, 2)
    gfx = [rect(-hw, top + G, hw, bottom - G)]
    return Sym(name, ref, gfx, pins, ref_at=(hw, round(top + G + 1.27, 2)),
               val_at=(hw, round(bottom - G - 1.27, 2)), desc=desc)


def power_sym(name, ground=False):
    if ground:
        gfx = [poly([(0, 0), (0, -1.27), (1.27, -1.27), (0, -2.54), (-1.27, -1.27), (0, -1.27)])]
        val_at = (0, -3.81)
    else:
        gfx = [poly([(-0.762, 1.27), (0, 2.54)]), poly([(0, 0), (0, 2.54)]), poly([(0, 2.54), (0.762, 1.27)])]
        val_at = (0, 3.556)
    return Sym(name, "#PWR", gfx, [P("1", name, "power_in", 0, 0, 90, length=0, hide=True)],
               power=True, ref_at=(0, -6.35), val_at=val_at)


def build_library():
    L = {}
    L["R"] = two_pin("R", "R", [rect(-2.54, -1.016, 2.54, 1.016, NOFILL)], desc="Resistor")
    L["C"] = two_pin("C", "C", [poly([(-0.508, -2.032), (-0.508, 2.032)]),
                                poly([(0.508, -2.032), (0.508, 2.032)]),
                                poly([(-2.54, 0), (-0.508, 0)]), poly([(0.508, 0), (2.54, 0)])],
                     desc="Capacitor")
    L["C_Pol"] = two_pin("C_Pol", "C", [rect(-0.762, -2.032, -0.254, 2.032, NOFILL),
                                        rect(0.254, -2.032, 0.762, 2.032, OUTFILL),
                                        poly([(-2.54, 0), (-0.762, 0)]), poly([(0.762, 0), (2.54, 0)]),
                                        text("+", -1.778, 1.778)],
                         desc="Polarised capacitor, pin 1 = +")
    L["L"] = two_pin("L", "L", [arc((-2.54, 0), (-1.905, 0.635), (-1.27, 0)),
                                arc((-1.27, 0), (-0.635, 0.635), (0, 0)),
                                arc((0, 0), (0.635, 0.635), (1.27, 0)),
                                arc((1.27, 0), (1.905, 0.635), (2.54, 0))], desc="Inductor")
    tri = poly([(-1.27, 1.27), (-1.27, -1.27), (1.27, 0), (-1.27, 1.27)])
    # KiCad convention: pin 1 = cathode (right), pin 2 = anode (left)
    L["D"] = two_pin("D", "D", [tri, poly([(1.27, 1.27), (1.27, -1.27)]),
                                poly([(-2.54, 0), (-1.27, 0)]), poly([(1.27, 0), (2.54, 0)])],
                     n1="2", n2="1", desc="Diode, pin 1 = K, pin 2 = A")
    L["D_Schottky"] = two_pin("D_Schottky", "D",
                              [tri, poly([(0.635, 0.635), (0.635, 1.27), (1.27, 1.27), (1.27, -1.27),
                                          (1.905, -1.27), (1.905, -0.635)]),
                               poly([(-2.54, 0), (-1.27, 0)]), poly([(1.27, 0), (2.54, 0)])],
                              n1="2", n2="1", desc="Schottky diode, pin 1 = K, pin 2 = A")
    L["SW_Push"] = two_pin("SW_Push", "SW", [circle(-2.032, 0, 0.508), circle(2.032, 0, 0.508),
                                             poly([(-2.54, 1.27), (2.54, 1.27)]),
                                             poly([(0, 1.27), (0, 2.54)])],
                           desc="Momentary push button")
    L["Q_NMOS_GSD"] = Sym("Q_NMOS_GSD", "Q",
                          [poly([(-2.54, 0), (-0.762, 0)]), poly([(-0.762, 1.905), (-0.762, -1.905)]),
                           poly([(0, 2.54), (0, 1.27)]), poly([(0, 0.635), (0, -0.635)]),
                           poly([(0, -1.27), (0, -2.54)]),
                           poly([(0, 1.905), (2.54, 1.905), (2.54, 2.54)]),
                           poly([(0, -1.905), (2.54, -1.905), (2.54, -2.54)]),
                           poly([(0, 0), (2.54, 0), (2.54, -1.905)]),
                           circle(1.27, 0, 3.302)],
                          [P("1", "G", "input", -5.08, 0, 0), P("3", "D", "passive", 2.54, 5.08, 270),
                           P("2", "S", "passive", 2.54, -5.08, 90)],
                          hide_pin_names=True, ref_at=(5.08, 1.27), val_at=(5.08, -1.27),
                          desc="N-channel MOSFET, SOT-23 G=1 S=2 D=3")
    L["LED_RGB_CA"] = box("LED_RGB_CA", "D",
                          [("1", "A", "passive")],
                          [("2", "R", "passive"), ("3", "G", "passive"), ("4", "B", "passive")],
                          min_w=10.16, desc="RGB LED, common anode (check pinout of chosen part)")
    for n in ("GND", "+12V", "-12V", "+5V", "+5VA", "+3V3", "VBUS"):
        L[n] = power_sym(n, ground=(n == "GND"))
    L["PWR_FLAG"] = Sym("PWR_FLAG", "#FLG",
                        [poly([(0, 0), (0, 1.27), (-1.016, 1.905), (0, 2.54), (1.016, 1.905), (0, 1.27)])],
                        [P("1", "pwr", "power_out", 0, 0, 90, length=0)], power=True,
                        hide_pin_names=True, hide_pin_numbers=True, ref_at=(0, 1.905), val_at=(0, 3.81))

    L["Eurorack_Power_2x5"] = box("Eurorack_Power_2x5", "J",
                                  [("1", "-12V", "passive"), ("3", "GND", "passive"), ("5", "GND", "passive"),
                                   ("7", "GND", "passive"), ("9", "+12V", "passive")],
                                  [("2", "-12V", "passive"), ("4", "GND", "passive"), ("6", "GND", "passive"),
                                   ("8", "GND", "passive"), ("10", "+12V", "passive")],
                                  desc="Eurorack 10-pin power header, red stripe = pin 1 = -12V")
    L["AP63205"] = box("AP63205", "U",
                       [("3", "VIN", "power_in"), ("2", "EN", "input"), ("4", "GND", "power_in")],
                       [("6", "BST", "passive"), ("5", "SW", "power_out"), ("1", "FB", "input")],
                       desc="Diodes AP63205WU 2 A sync buck, fixed 5.0 V, TSOT-26")
    L["AP2112K-3.3"] = box("AP2112K-3.3", "U",
                           [("1", "VIN", "power_in"), ("3", "EN", "input"), ("2", "GND", "power_in")],
                           [("5", "VOUT", "power_out"), ("4", "NC", "no_connect"), None],
                           desc="Diodes AP2112K-3.3 600 mA LDO, SOT-23-5")
    L["L78L05"] = box("L78L05", "U",
                      [("3", "VIN", "power_in"), ("2", "GND", "power_in")],
                      [("1", "VOUT", "power_out"), None],
                      desc="100 mA 5 V linear regulator, SOT-89 (1=OUT 2=GND 3=IN)")
    esp_left = [("2", "3V3", "power_in"), ("3", "EN", "input"), None,
                ("27", "IO0", "bidirectional"), ("39", "IO1", "bidirectional"), ("38", "IO2", "bidirectional"),
                ("15", "IO3", "bidirectional"), ("4", "IO4", "bidirectional"), ("5", "IO5", "bidirectional"),
                ("6", "IO6", "bidirectional"), ("7", "IO7", "bidirectional"), ("12", "IO8", "bidirectional"),
                ("17", "IO9", "bidirectional"), ("18", "IO10", "bidirectional"), ("19", "IO11", "bidirectional"),
                ("20", "IO12", "bidirectional"), ("21", "IO13", "bidirectional"), ("22", "IO14", "bidirectional"),
                ("8", "IO15", "bidirectional"), ("9", "IO16", "bidirectional"), None,
                ("1", "GND", "power_in"), ("40", "GND", "power_in"), ("41", "EPAD", "power_in")]
    esp_right = [("10", "IO17", "bidirectional"), ("11", "IO18", "bidirectional"),
                 ("13", "IO19/USB_D-", "bidirectional"), ("14", "IO20/USB_D+", "bidirectional"),
                 ("23", "IO21", "bidirectional"), ("28", "IO35", "bidirectional"),
                 ("29", "IO36", "bidirectional"), ("30", "IO37", "bidirectional"),
                 ("31", "IO38", "bidirectional"), ("32", "IO39", "bidirectional"),
                 ("33", "IO40", "bidirectional"), ("34", "IO41", "bidirectional"),
                 ("35", "IO42", "bidirectional"), ("26", "IO45", "bidirectional"),
                 ("16", "IO46", "bidirectional"), ("24", "IO47", "bidirectional"),
                 ("25", "IO48", "bidirectional"), ("36", "RXD0", "bidirectional"),
                 ("37", "TXD0", "bidirectional")]
    L["ESP32-S3-WROOM-1"] = box("ESP32-S3-WROOM-1", "U", esp_left, esp_right,
                                desc="Espressif ESP32-S3-WROOM-1 Wi-Fi + BLE 5 module")
    L["USBLC6-2SC6"] = box("USBLC6-2SC6", "U",
                           [("1", "I/O1", "passive"), ("3", "I/O2", "passive"), ("2", "GND", "passive")],
                           [("6", "I/O1", "passive"), ("4", "I/O2", "passive"), ("5", "VBUS", "passive")],
                           desc="ST USBLC6-2SC6 USB ESD protection, SOT-23-6")
    L["USB_C_Receptacle_USB2"] = box("USB_C_Receptacle_USB2", "J",
                                     [("A4", "VBUS", "passive"), ("B4", "VBUS", "passive"),
                                      ("A9", "VBUS", "passive"), ("B9", "VBUS", "passive"), None,
                                      ("A1", "GND", "passive"), ("B1", "GND", "passive"),
                                      ("A12", "GND", "passive"), ("B12", "GND", "passive"),
                                      ("S1", "SHIELD", "passive")],
                                     [("A5", "CC1", "passive"), ("B5", "CC2", "passive"), None,
                                      ("A6", "D+", "passive"), ("B6", "D+", "passive"),
                                      ("A7", "D-", "passive"), ("B7", "D-", "passive"), None,
                                      ("A8", "SBU1", "passive"), ("B8", "SBU2", "passive")],
                                     desc="USB 2.0 Type-C receptacle (16 pin)")
    L["DAC8565"] = box("DAC8565", "U",
                       [("4", "AVDD", "power_in"), ("12", "IOVDD", "power_in"), None,
                        ("9", "~{SYNC}", "input"), ("10", "SCLK", "input"), ("11", "DIN", "input"),
                        ("16", "LDAC", "input"), ("15", "~{ENABLE}", "input"), ("13", "~{RST}", "input"),
                        ("14", "RSTSEL", "input"), None, ("6", "GND", "power_in")],
                       [("1", "VOUTA", "output"), ("2", "VOUTB", "output"), ("7", "VOUTC", "output"),
                        ("8", "VOUTD", "output"), None, ("3", "VREFH/VREFOUT", "bidirectional"),
                        ("5", "VREFL", "input")],
                       desc="TI DAC8565 quad 16-bit SPI DAC with 2.5 V reference, TSSOP-16")
    L["OPA4172"] = box("OPA4172", "U",
                       [("3", "+INA", "input"), ("2", "-INA", "input"), ("5", "+INB", "input"),
                        ("6", "-INB", "input"), ("10", "+INC", "input"), ("9", "-INC", "input"),
                        ("12", "+IND", "input"), ("13", "-IND", "input"), None,
                        ("4", "V+", "power_in"), ("11", "V-", "power_in")],
                       [("1", "OUTA", "output"), None, ("7", "OUTB", "output"), None,
                        ("8", "OUTC", "output"), None, ("14", "OUTD", "output")],
                       desc="TI OPA4172 quad 36 V rail-to-rail-output op-amp, SOIC-14")
    L["OPA2172"] = box("OPA2172", "U",
                       [("3", "+INA", "input"), ("2", "-INA", "input"), ("5", "+INB", "input"),
                        ("6", "-INB", "input"), None, ("8", "V+", "power_in"), ("4", "V-", "power_in")],
                       [("1", "OUTA", "output"), None, ("7", "OUTB", "output")],
                       desc="TI OPA2172 dual 36 V rail-to-rail-output op-amp, SOIC-8")
    L["H11L1"] = box("H11L1", "U",
                     [("1", "A", "passive"), ("2", "K", "passive"), ("3", "NC", "no_connect")],
                     [("6", "VCC", "power_in"), ("4", "VO", "open_collector"), ("5", "GND", "power_in")],
                     desc="Schmitt-trigger optocoupler, open-collector, VCC 3-15 V")
    L["74LVC1G17"] = box("74LVC1G17", "U",
                         [("2", "A", "input"), ("1", "NC", "no_connect"), ("3", "GND", "power_in")],
                         [("4", "Y", "output"), None, ("5", "VCC", "power_in")],
                         desc="Single Schmitt-trigger buffer, SOT-23-5")
    L["Jack_Mono_Switched"] = box("Jack_Mono_Switched", "J",
                                  [("T", "T", "passive"), ("TN", "TN", "passive"), ("S", "S", "passive")], [],
                                  min_w=10.16, desc="3.5 mm mono jack (Thonkiconn PJ398SM)")
    L["Jack_TRS"] = box("Jack_TRS", "J",
                        [("T", "T", "passive"), ("R", "R", "passive"), ("S", "S", "passive")], [],
                        min_w=10.16, desc="3.5 mm stereo jack (Thonkiconn PJ366ST)")
    L["Conn_01x06"] = box("Conn_01x06", "J",
                          [(str(i), f"Pin_{i}", "passive") for i in range(1, 7)], [], min_w=10.16,
                          desc="1x6 pin header")
    return L


LIB = build_library()

# ---------------------------------------------------------------------------
# Parts and nets.  pins: {pin_number: net or None (no-connect)}
# ---------------------------------------------------------------------------

FP = {
    "R0603": "Resistor_SMD:R_0603_1608Metric",
    "C0603": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
}


def part(ref, sym, value, at, pins, fp="", mpn="", note=""):
    return dict(ref=ref, sym=sym, value=value, at=at, pins=pins, fp=fp, mpn=mpn, note=note)


def R(ref, value, at, a, b, note="", tol=""):
    return part(ref, "R", value, at, {"1": a, "2": b}, FP["R0603"], note=note)


def C(ref, value, at, a, b, fp="C0603", note=""):
    return part(ref, "C", value, at, {"1": a, "2": b}, FP[fp], note=note)


SHEETS = {}

# ---- Power -----------------------------------------------------------------
SHEETS["power"] = dict(title="Power: eurorack input, reverse protection, regulators", parts=[
    part("J1", "Eurorack_Power_2x5", "Eurorack 10-pin", (50.8, 76.2),
         {"1": "-12V_RAW", "2": "-12V_RAW", "3": "GND", "4": "GND", "5": "GND", "6": "GND",
          "7": "GND", "8": "GND", "9": "+12V_RAW", "10": "+12V_RAW"},
         "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical", "Shrouded 2x5 IDC header"),
    part("D1", "D_Schottky", "B5819W", (106.68, 60.96), {"2": "+12V_RAW", "1": "+12V"},
         "Diode_SMD:D_SOD-123", "B5819W", "Reverse-polarity protection, +12 V"),
    part("D2", "D_Schottky", "B5819W", (106.68, 91.44), {"2": "-12V", "1": "-12V_RAW"},
         "Diode_SMD:D_SOD-123", "B5819W", "Reverse-polarity protection, -12 V"),
    part("C1", "C_Pol", "22uF 25V", (106.68, 71.12), {"1": "+12V", "2": "GND"},
         "Capacitor_SMD:CP_Elec_5x5.4", note="Bulk +12 V"),
    part("C2", "C_Pol", "22uF 25V", (106.68, 101.6), {"1": "GND", "2": "-12V"},
         "Capacitor_SMD:CP_Elec_5x5.4", note="Bulk -12 V"),
    C("C3", "100nF", (106.68, 81.28), "+12V", "GND"),
    C("C4", "100nF", (106.68, 111.76), "GND", "-12V"),
    part("FLG1", "PWR_FLAG", "PWR_FLAG", (137.16, 60.96), {"1": "+12V"}),
    part("FLG2", "PWR_FLAG", "PWR_FLAG", (137.16, 91.44), {"1": "-12V"}),
    part("FLG3", "PWR_FLAG", "PWR_FLAG", (25.4, 116.84), {"1": "GND"}),

    # 5 V buck for the digital side
    part("U1", "AP63205", "AP63205WU", (190.5, 71.12),
         {"3": "+12V", "2": "+12V", "4": "GND", "6": "BUCK_BST", "5": "BUCK_SW", "1": "+5V_BUCK"},
         "Package_TO_SOT_SMD:TSOT-23-6", "AP63205WU-7", "12 V -> 5 V, 2 A sync buck"),
    C("C5", "10uF 25V", (190.5, 99.06), "+12V", "GND", "C1206"),
    C("C6", "100nF", (238.76, 55.88), "BUCK_BST", "BUCK_SW"),
    part("L1", "L", "4.7uH", (238.76, 71.12), {"1": "BUCK_SW", "2": "+5V_BUCK"},
         "Inductor_SMD:L_Bourns_SRN4018", "Bourns SRN4018-4R7M", "Isat > 2 A"),
    C("C7", "22uF", (238.76, 86.36), "+5V_BUCK", "GND", "C1206"),
    C("C8", "22uF", (238.76, 96.52), "+5V_BUCK", "GND", "C1206"),
    part("D3", "D_Schottky", "B5819W", (279.4, 71.12), {"2": "+5V_BUCK", "1": "+5V"},
         "Diode_SMD:D_SOD-123", "B5819W", "OR-ing with USB VBUS"),
    part("D4", "D_Schottky", "B5819W", (279.4, 86.36), {"2": "VBUS", "1": "+5V"},
         "Diode_SMD:D_SOD-123", "B5819W", "USB bench power, blocks back-feed into host"),
    part("FLG4", "PWR_FLAG", "PWR_FLAG", (309.88, 71.12), {"1": "+5V"}),

    # 3.3 V LDO
    part("U2", "AP2112K-3.3", "AP2112K-3.3", (190.5, 152.4),
         {"1": "+5V", "3": "+5V", "2": "GND", "5": "+3V3", "4": None},
         "Package_TO_SOT_SMD:SOT-23-5", "AP2112K-3.3TRG1", "5 V -> 3.3 V, 600 mA"),
    C("C9", "10uF", (147.32, 167.64), "+5V", "GND", "C0805"),
    C("C10", "22uF", (238.76, 152.4), "+3V3", "GND", "C1206"),
    C("C11", "100nF", (238.76, 162.56), "+3V3", "GND"),

    # Clean 5 V for the DAC
    part("U3", "L78L05", "L78L05", (190.5, 213.36), {"3": "+12V", "2": "GND", "1": "+5VA"},
         "Package_TO_SOT_SMD:SOT-89-3", "L78L05ACUTR", "Analog 5 V, DAC only"),
    C("C12", "330nF", (147.32, 223.52), "+12V", "GND"),
    C("C13", "10uF", (238.76, 213.36), "+5VA", "GND", "C0805"),
    C("C14", "100nF", (238.76, 223.52), "+5VA", "GND"),
])

# ---- MCU + USB -----------------------------------------------------------------
esp_pins = {
    "2": "+3V3", "3": "EN", "1": "GND", "40": "GND", "41": "GND",
    "27": "BTN", "4": "LED_R", "5": "LED_G", "6": "LED_B",
    "17": "DAC_LDAC", "18": "DAC_SYNC", "19": "DAC_DIN", "20": "DAC_SCLK",
    "10": "MIDI_TX", "11": "MIDI_RX",
    "13": "USB_D-", "14": "USB_D+",
    "36": "DBG_RXD0", "37": "DBG_TXD0",
}
for n in ("39", "38", "15", "7", "12", "21", "22", "8", "9", "23", "28", "29", "30", "31", "32",
          "33", "34", "35", "26", "16", "24", "25"):
    esp_pins[n] = None

SHEETS["mcu"] = dict(title="MCU: ESP32-S3 module, reset, debug header, USB-C", parts=[
    part("U4", "ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8", (152.4, 101.6), esp_pins,
         "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8",
         "Antenna must overhang the PCB edge / keep-out, away from the panel"),
    C("C15", "22uF", (63.5, 50.8), "+3V3", "GND", "C1206"),
    C("C16", "100nF", (63.5, 60.96), "+3V3", "GND"),
    R("R1", "10k", (63.5, 76.2), "+3V3", "EN"),
    C("C17", "1uF", (63.5, 86.36), "EN", "GND"),
    part("SW2", "SW_Push", "RESET", (63.5, 96.52), {"1": "EN", "2": "GND"},
         "Button_Switch_SMD:SW_SPST_PTS810", "C&K PTS810", "PCB-mounted reset"),
    part("J2", "Conn_01x06", "Debug/UART", (279.4, 165.1),
         {"1": "+3V3", "2": "DBG_TXD0", "3": "DBG_RXD0", "4": "EN", "5": "BTN", "6": "GND"},
         "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
         note="Optional; USB-C is the normal flashing path"),

    part("J3", "USB_C_Receptacle_USB2", "USB-C", (68.58, 172.72),
         {"A4": "VBUS", "B4": "VBUS", "A9": "VBUS", "B9": "VBUS",
          "A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "S1": "GND",
          "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_CONN_D+", "B6": "USB_CONN_D+",
          "A7": "USB_CONN_D-", "B7": "USB_CONN_D-", "A8": None, "B8": None},
         "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "GCT USB4105-GF-A"),
    R("R2", "5.1k", (124.46, 157.48), "USB_CC1", "GND", note="UFP Rd"),
    R("R3", "5.1k", (124.46, 165.1), "USB_CC2", "GND", note="UFP Rd"),
    part("U5", "USBLC6-2SC6", "USBLC6-2SC6", (167.64, 182.88),
         {"1": "USB_CONN_D+", "6": "USB_D+", "3": "USB_CONN_D-", "4": "USB_D-", "2": "GND", "5": "VBUS"},
         "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6"),
    part("FLG5", "PWR_FLAG", "PWR_FLAG", (124.46, 205.74), {"1": "VBUS"}),
])

# ---- DAC + outputs -----------------------------------------------------------------
dac_parts = [
    part("U6", "DAC8565", "DAC8565IAPW", (73.66, 88.9),
         {"4": "+5VA", "12": "+3V3", "9": "DAC_SYNC", "10": "DAC_SCLK", "11": "DAC_DIN",
          "16": "DAC_LDAC", "15": "GND", "13": "+3V3", "14": "GND", "6": "GND",
          "1": "DAC_A", "2": "DAC_B", "7": "DAC_C", "8": "DAC_D", "3": "VREF", "5": "GND"},
         "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "DAC8565IAPWR",
         "ENABLE tied low, RST tied high (reset = zero scale via RSTSEL=0)"),
    C("C18", "100nF", (30.48, 50.8), "+5VA", "GND"),
    C("C19", "1uF", (30.48, 60.96), "+5VA", "GND"),
    C("C20", "100nF", (30.48, 71.12), "+3V3", "GND"),

    part("U7", "OPA2172", "OPA2172", (73.66, 172.72),
         {"3": "VREF", "2": "VREF_BUF", "1": "VREF_BUF", "5": "GND", "6": "OPB_SPARE", "7": "OPB_SPARE",
          "8": "+12V", "4": "-12V"},
         "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "OPA2172IDR",
         "A: 2.5 V reference buffer for the output offset. B: unused, wired as grounded follower"),
    C("C21", "100nF", (30.48, 152.4), "+12V", "GND"),
    C("C22", "100nF", (30.48, 162.56), "GND", "-12V"),
    C("C23", "1uF", (124.46, 205.74), "VREF_BUF", "GND", note="Optional, check stability; fit 0R+1uF"),

    part("U8", "OPA4172", "OPA4172", (205.74, 88.9),
         {"3": "DAC_A", "2": "INV_1", "1": "OP_1", "5": "DAC_B", "6": "INV_2", "7": "OP_2",
          "10": "DAC_C", "9": "INV_3", "8": "OP_3", "12": "DAC_D", "13": "INV_4", "14": "OP_4",
          "4": "+12V", "11": "-12V"},
         "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "OPA4172IDR",
         "Gain 6, offset -5 V: Vout = 6*Vdac - 5 V, range -5 V .. +10 V"),
    C("C24", "100nF", (160.02, 160.02), "+12V", "GND"),
    C("C25", "100nF", (160.02, 170.18), "GND", "-12V"),
    C("C26", "10uF 25V", (160.02, 180.34), "+12V", "GND", "C1206"),
    C("C27", "10uF 25V", (160.02, 190.5), "GND", "-12V", "C1206"),
]
# per-channel output stage
for ch in range(1, 5):
    y = 30.48 + (ch - 1) * 60.96
    i = ch - 1
    dac_parts += [
        part(f"R{10 + i * 10 + 0}", "R", "10k 0.1%", (284.48, y), {"1": f"INV_{ch}", "2": "GND"},
             FP["R0603"], note="Rg"),
        part(f"R{10 + i * 10 + 1}", "R", "15k 0.1%", (284.48, y + 7.62), {"1": f"INV_{ch}", "2": "VREF_BUF"},
             FP["R0603"], note="Ro, sets -5 V offset"),
        part(f"R{10 + i * 10 + 2}", "R", "30k 0.1%", (284.48, y + 15.24), {"1": f"INV_{ch}", "2": f"CV{ch}"},
             FP["R0603"], note="Rf, sensed after Riso so the jack voltage is load independent"),
        part(f"C{30 + i}", "C", "220pF C0G", (284.48, y + 22.86), {"1": f"INV_{ch}", "2": f"OP_{ch}"},
             FP["C0603"], note="Cf, inner feedback for stability with Riso"),
        part(f"R{10 + i * 10 + 3}", "R", "1k", (284.48, y + 30.48), {"1": f"OP_{ch}", "2": f"CV{ch}"},
             FP["R0603"], note="Riso, short-circuit / cable capacitance isolation"),
        part(f"J{4 + i}", "Jack_Mono_Switched", f"CV{ch} OUT", (355.6, y + 15.24),
             {"T": f"CV{ch}", "TN": None, "S": "GND"},
             "widi:Thonkiconn_PJ398SM", "Thonkiconn PJ398SM"),
    ]
SHEETS["dac"] = dict(title="CV outputs: 16-bit DAC, reference buffer, -5..+10 V scaling, jacks",
                     parts=dac_parts)

# ---- MIDI + UI -----------------------------------------------------------------
SHEETS["midi_ui"] = dict(title="MIDI in/out (TRS Type A), RGB button", parts=[
    # MIDI IN
    part("J8", "Jack_TRS", "MIDI IN", (38.1, 60.96), {"T": "MIDIIN_5", "R": "MIDIIN_4", "S": None},
         "widi:Thonkiconn_PJ366ST", "Thonkiconn PJ366ST",
         "TRS Type A: Tip = MIDI pin 5, Ring = pin 4, Sleeve = shield (not connected on input)"),
    R("R50", "220", (86.36, 45.72), "MIDIIN_4", "OPTO_A"),
    part("D5", "D", "1N4148W", (86.36, 60.96), {"2": "MIDIIN_5", "1": "OPTO_A"},
         "Diode_SMD:D_SOD-123", "1N4148W", "Reverse protection for opto LED"),
    part("U9", "H11L1", "H11L1M", (152.4, 55.88),
         {"1": "OPTO_A", "2": "MIDIIN_5", "3": None, "6": "+3V3", "4": "MIDI_RX", "5": "GND"},
         "Package_DIP:SMDIP-6_W9.53mm", "H11L1SM"),
    R("R51", "1k", (205.74, 45.72), "+3V3", "MIDI_RX", note="Opto output pull-up"),
    C("C40", "100nF", (205.74, 76.2), "+3V3", "GND"),

    # MIDI OUT
    part("U10", "74LVC1G17", "74LVC1G17", (86.36, 127),
         {"2": "MIDI_TX", "1": None, "3": "GND", "4": "MIDIOUT_BUF", "5": "+3V3"},
         "Package_TO_SOT_SMD:SOT-23-5", "SN74LVC1G17DBVR", "Protects the ESP32 pin from the cable"),
    C("C41", "100nF", (38.1, 142.24), "+3V3", "GND"),
    R("R52", "10", (147.32, 127), "MIDIOUT_BUF", "MIDIOUT_5", note="MIDI 1.0 3.3 V spec: RC"),
    R("R53", "33", (147.32, 116.84), "+3V3", "MIDIOUT_4", note="MIDI 1.0 3.3 V spec: RA"),
    part("J9", "Jack_TRS", "MIDI OUT", (203.2, 121.92), {"T": "MIDIOUT_5", "R": "MIDIOUT_4", "S": "GND"},
         "widi:Thonkiconn_PJ366ST", "Thonkiconn PJ366ST", "TRS Type A"),

    # Button
    part("SW1", "SW_Push", "BUTTON", (86.36, 195.58), {"1": "BTN", "2": "GND"},
         "widi:Illuminated_Tactile_RGB", "Illuminated tactile switch, RGB",
         "Panel button. Also IO0: hold while powering up for ROM download mode"),
    R("R54", "10k", (86.36, 185.42), "+3V3", "BTN"),
    C("C42", "100nF", (86.36, 205.74), "BTN", "GND", note="Debounce / EMI"),

    # RGB LED (inside the button), common anode on +5V, low-side MOSFETs
    part("D6", "LED_RGB_CA", "RGB LED (in SW1)", (325.12, 175.26),
         {"1": "+5V", "2": "LED_RK", "3": "LED_GK", "4": "LED_BK"},
         note="Part of SW1 if an illuminated switch is used"),
    R("R55", "150", (279.4, 160.02), "LED_RK", "LED_RD", note="~15 mA red"),
    R("R56", "100", (279.4, 175.26), "LED_GK", "LED_GD", note="~15 mA green"),
    R("R57", "100", (279.4, 190.5), "LED_BK", "LED_BD", note="~15 mA blue"),
]
    + [x for k, (col, gpio) in enumerate((("R", "LED_R"), ("G", "LED_G"), ("B", "LED_B"))) for x in (
        part(f"Q{k + 1}", "Q_NMOS_GSD", "2N7002", (218.44, 162.56 + k * 22.86),
             {"1": f"{gpio}_G", "3": f"LED_{col}D", "2": "GND"},
             "Package_TO_SOT_SMD:SOT-23", "2N7002"),
        R(f"R{58 + k * 2}", "100", (182.88, 162.56 + k * 22.86), gpio, f"{gpio}_G"),
        R(f"R{59 + k * 2}", "100k", (182.88, 170.18 + k * 22.86), f"{gpio}_G", "GND"),
    )])

ORDER = ["power", "mcu", "dac", "midi_ui"]
SHEET_NAMES = {"power": "Power", "mcu": "MCU & USB", "dac": "CV outputs", "midi_ui": "MIDI & UI"}
POWER_NETS = {"GND", "+12V", "-12V", "+5V", "+5VA", "+3V3", "VBUS"}

# ---------------------------------------------------------------------------
# Writer
# ---------------------------------------------------------------------------

ROOT_UUID = uid("root")


def net_sheets():
    m = {}
    for s, d in SHEETS.items():
        for p in d["parts"]:
            for n in p["pins"].values():
                if n:
                    m.setdefault(n, set()).add(s)
    return m


def r2(v):
    return round(v, 2)


def write_sheet(key, out_dir, page):
    d = SHEETS[key]
    nets = net_sheets()
    sheet_uuid = uid("sheet", key)
    inst_path = f"/{ROOT_UUID}/{sheet_uuid}"
    items = []
    used_syms = set()
    pwr_n = [0]

    def pwr_ref():
        pwr_n[0] += 1
        return f"#PWR{page:01d}{pwr_n[0]:02d}"

    def place_symbol(symname, ref, value, x, y, fp="", mpn="", note="", hide_ref=False):
        sym = LIB[symname]
        used_syms.add(symname)
        u = uid(key, "sym", ref)
        rx, ry = sym.ref_at
        vx, vy = sym.val_at
        s = [f'(symbol (lib_id {q("widi:" + symname)}) (at {x} {y} 0) (unit 1)'
             f' (in_bom {"no" if sym.power else "yes"}) (on_board {"no" if sym.power else "yes"}) (dnp no)'
             f' (uuid {u})\n']
        just = None if sym.power or symname in TWO_PIN else "right"
        s.append(f'  (property "Reference" {q(ref)} (at {r2(x + rx)} {r2(y - ry)} 0) '
                 f'{fnt(hide=hide_ref or sym.power, justify=just)})\n')
        s.append(f'  (property "Value" {q(value)} (at {r2(x + vx)} {r2(y - vy)} 0) {fnt(justify=just)})\n')
        s.append(f'  (property "Footprint" {q(fp)} (at {x} {y} 0) {fnt(hide=True)})\n')
        s.append(f'  (property "Datasheet" "" (at {x} {y} 0) {fnt(hide=True)})\n')
        if mpn:
            s.append(f'  (property "MPN" {q(mpn)} (at {x} {y} 0) {fnt(hide=True)})\n')
        if note:
            s.append(f'  (property "Note" {q(note)} (at {x} {y} 0) {fnt(hide=True)})\n')
        for p in sym.pins:
            s.append(f'  (pin {q(p["num"])} (uuid {uid(key, "pin", ref, p["num"])}))\n')
        s.append(f'  (instances (project {q(PROJECT)} (path {q(inst_path)} (reference {q(ref)}) (unit 1))))\n')
        s.append(")")
        items.append("".join(s))

    for p in d["parts"]:
        sym = LIB[p["sym"]]
        x, y = p["at"]
        if sym.power:  # PWR_FLAG
            place_symbol(p["sym"], f"#FLG{page}{p['ref'][3:]:0>2}", "PWR_FLAG", x, y)
            net = p["pins"]["1"]
            pr = pwr_ref()
            # power symbol of the same net right on top so the flag joins the net
            place_symbol(net, pr, net, x, y) if net in POWER_NETS else None
            if net not in POWER_NETS:
                raise SystemExit(f"PWR_FLAG on non power net {net}")
            continue
        place_symbol(p["sym"], p["ref"], p["value"], x, y, p["fp"], p["mpn"], p["note"])
        for num, net in p["pins"].items():
            pin = sym.pin(num)
            px, py = r2(x + pin["x"]), r2(y - pin["y"])
            if net is None:
                items.append(f"(no_connect (at {px} {py}) (uuid {uid(key, 'nc', p['ref'], num)}))")
                continue
            a = pin["angle"]
            # outward direction in schematic coordinates (y down)
            dx = -round(math.cos(math.radians(a)))
            dy = round(math.sin(math.radians(a)))
            stub = G
            if net in POWER_NETS and dx != 0 and p["sym"] not in TWO_PIN:
                # stagger power symbols on adjacent rows so they do not overlap
                stub = G if round(pin["y"] / G) % 2 == 0 else 4 * G
            ex, ey = r2(px + dx * stub), r2(py + dy * stub)
            items.append(f"(wire (pts (xy {px} {py}) (xy {ex} {ey})) {THIN} (uuid {uid(key, 'w', p['ref'], num)}))")
            if net in POWER_NETS:
                place_symbol(net, pwr_ref(), net, ex, ey)
                continue
            if dx < 0:
                ang, just = 180, "right"
            elif dx > 0:
                ang, just = 0, "left"
            elif dy < 0:
                ang, just = 90, "left"
            else:
                ang, just = 270, "right"
            lu = uid(key, "lbl", p["ref"], num)
            if len(nets[net]) > 1:
                items.append(f"(global_label {q(net)} (shape bidirectional) (at {ex} {ey} {ang}) "
                             f"(fields_autoplaced) {fnt(justify=just)} (uuid {lu})\n"
                             f'  (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {ey} 0) '
                             f"{fnt(hide=True)}))")
            else:
                items.append(f"(label {q(net)} (at {ex} {ey} {ang}) (fields_autoplaced) "
                             f"{fnt(justify=just + ' bottom')} (uuid {lu}))")

    return finish(out_dir, f"{key}.kicad_sch", uid("file", key), d["title"], used_syms, items, page)


TWO_PIN = {"R", "C", "C_Pol", "L", "D", "D_Schottky", "SW_Push"}


def finish(out_dir, fname, file_uuid, title, used_syms, items, page, root_extra=""):
    lib = "\n".join("  " + LIB[s].sexpr() for s in sorted(used_syms))
    body = "\n".join("  " + it for it in items)
    txt = (f'(kicad_sch (version 20230121) (generator eeschema)\n'
           f'  (uuid {file_uuid})\n'
           f'  (paper "A3")\n'
           f'  (title_block (title {q(title)}) (date "2026-12-17") (rev "0.1") (company "widi-module")\n'
           f'    (comment 1 "6HP BLE MIDI to CV eurorack module, pairs with M-VAVE FM-1")\n'
           f'    (comment 2 "Generated draft, not yet built or tested"))\n'
           f'  (lib_symbols\n{lib}\n  )\n{body}\n{root_extra})\n')
    with open(os.path.join(out_dir, fname), "w") as f:
        f.write(txt)


def write_root(out_dir):
    items = []
    x, y = 30.48, 40.64
    for i, key in enumerate(ORDER):
        su = uid("sheet", key)
        sx, sy = x + (i % 2) * 120, y + (i // 2) * 60
        items.append(
            f'(sheet (at {sx} {sy}) (size 81.28 33.02) (fields_autoplaced)\n'
            f'    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid {su})\n'
            f'    (property "Sheetname" {q(SHEET_NAMES[key])} (at {sx} {r2(sy - 0.71)} 0) {fnt(justify="left bottom")})\n'
            f'    (property "Sheetfile" {q(key + ".kicad_sch")} (at {sx} {r2(sy + 33.61)} 0) {fnt(justify="left top")})\n'
            f'    (instances (project {q(PROJECT)} (path {q("/" + ROOT_UUID)} (page {q(str(i + 2))}))))\n'
            f'  )')
        items.append(f'(text {q(SHEETS[key]["title"])} (at {sx + 2.54} {sy + 15.24} 0) {fnt(justify="left bottom")} '
                     f'(uuid {uid("roottext", key)}))')
    notes = ["widi-module rev 0.1: BLE MIDI (M-VAVE FM-1, iPhone) -> 4 CV/gate outputs + TRS MIDI in/out",
             "See hardware/README.md for the block diagram, part choices and design notes.",
             "Rails: +12V/-12V from the bus (Schottky protected), +5V buck (or USB VBUS), +3V3 LDO, +5VA analog LDO.",
             "CV outputs: Vout = 6 x Vdac - 5 V  ->  -5 V .. +10 V, 16-bit, ~0.23 mV/LSB (1V/oct ~ 0.28 cent/LSB)."]
    for k, t in enumerate(notes):
        items.append(f'(text {q(t)} (at 30.48 {170 + k * 7.62} 0) {fnt(size=1.778, justify="left bottom")} '
                     f'(uuid {uid("note", k)}))')
    pages = "\n".join(f'    (path {q("/" + uid("sheet", k))} (page {q(str(i + 2))}))' for i, k in enumerate(ORDER))
    extra = f'  (sheet_instances\n    (path "/" (page "1"))\n{pages}\n  )\n'
    finish(out_dir, f"{PROJECT}.kicad_sch", ROOT_UUID, "widi-module: BLE MIDI to CV", set(), items, 1, extra)


def write_library(out_dir):
    with open(os.path.join(out_dir, "widi.kicad_sym"), "w") as f:
        f.write("(kicad_symbol_lib (version 20220914) (generator gen_schematic)\n")
        for s in sorted(LIB):
            f.write("  " + LIB[s].sexpr(lib_prefix=False) + "\n")
        f.write(")\n")
    with open(os.path.join(out_dir, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table\n  (lib (name "widi")(type "KiCad")(uri "${KIPRJMOD}/widi.kicad_sym")'
                '(options "")(descr "widi-module symbols"))\n)\n')


def write_bom(out_dir):
    rows = []
    for key in ORDER:
        for p in SHEETS[key]["parts"]:
            if LIB[p["sym"]].power:
                continue
            rows.append((p["ref"], p["value"], p["mpn"], p["fp"], SHEET_NAMES[key], p["note"]))
    import csv
    with open(os.path.join(out_dir, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Reference", "Value", "MPN", "Footprint", "Sheet", "Note"])
        w.writerows(rows)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "kicad")
    os.makedirs(out_dir, exist_ok=True)
    for i, key in enumerate(ORDER):
        write_sheet(key, out_dir, i + 2)
    write_root(out_dir)
    write_library(out_dir)
    write_bom(out_dir)


if __name__ == "__main__":
    main()
