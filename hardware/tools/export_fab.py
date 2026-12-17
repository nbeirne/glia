#!/usr/bin/env python3
"""Export fabrication files for JLCPCB (Gerbers, drills, BOM and CPL).

    python3 tools/export_fab.py

Writes fab/main/ (4-layer main board, assembled) and fab/panel/ (front panel, bare PCB).
Needs kicad-cli (KiCad 7 or newer) on the PATH.
"""
import csv
import os
import re
import shutil
import subprocess
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.join(HERE, '..')
FAB = os.path.join(HW, 'fab')

# LCSC part numbers. JLCPCB "basic" parts have no extra loading fee; the rest are "extended".
# Blank = source by MPN in JLCPCB's BOM tool (or global sourcing) before ordering.
LCSC = {
    ('100nF', 'C_0603'): 'C14663',     # basic
    ('1uF', 'C_0603'): 'C15849',       # basic
    ('330nF', 'C_0603'): 'C21120',     # basic
    ('220pF C0G', 'C_0603'): 'C1603',  # basic
    ('10uF', 'C_0805'): 'C15850',      # basic
    ('10uF 25V', 'C_1206'): 'C13585',  # basic
    ('22uF', 'C_1206'): 'C12891',      # basic
    ('10k', 'R_0603'): 'C25804',       # basic
    ('1k', 'R_0603'): 'C21190',        # basic
    ('5.1k', 'R_0603'): 'C23186',      # basic
    ('220', 'R_0603'): 'C22962',       # basic
    ('33', 'R_0603'): 'C23140',        # basic
    ('10', 'R_0603'): 'C22859',        # basic
    ('1.2k', 'R_0805'): 'C17379',      # basic
    ('10k 0.1%', 'R_0603'): 'C328421',  # RESI PTFR0603B10K0P9, extended
    ('15k 0.1%', 'R_0603'): '',        # e.g. RESI PTFR0603B15K0P9
    ('30k 0.1%', 'R_0603'): '',        # e.g. RESI PTFR0603B30K0P9
    ('B5819W', 'D_SOD-123'): 'C8598',  # basic
    ('1N4148W', 'D_SOD-123'): 'C81598',  # basic
    ('2N7002', 'SOT-23'): 'C8545',     # basic
    ('L78L05', 'SOT-89-3'): 'C43116',
    ('AP63203WU', 'TSOT-23-6'): 'C780769',
    ('3.9uH', 'L_Bourns-SRN4018'): '',  # SRN4018-3R9M; SRN4018-4R7M is C780206 if 3.9 uH is short
    ('ESP32-S3-WROOM-1-N8', 'ESP32-S3-WROOM-1'): 'C2913198',
    ('DAC8565IAPW', 'TSSOP-16'): 'C69596',
    ('OPA2172', 'SOIC-8'): 'C545167',
    ('OPA4172', 'SOIC-14'): 'C2057383',
    ('H11L1M', 'SMDIP-6'): 'C899473',  # onsemi H11L1SM
    ('USB-C', 'USB_C_Receptacle_GCT_USB4105'): 'C3020560',
}
MPN = {
    '10k 0.1%': 'PTFR0603B10K0P9', '15k 0.1%': 'PTFR0603B15K0P9', '30k 0.1%': 'PTFR0603B30K0P9',
    '3.9uH': 'Bourns SRN4018-3R9M', 'H11L1M': 'onsemi H11L1SM', 'L78L05': 'ST L78L05ACUTR',
    'AP63203WU': 'Diodes AP63203WU-7', 'OPA2172': 'TI OPA2172IDR', 'OPA4172': 'TI OPA4172IDR',
    'DAC8565IAPW': 'TI DAC8565IAPWR', 'USB-C': 'GCT USB4105-GF-A',
}
# Soldered by hand after assembly (not stocked at LCSC, or cheaper by hand).
HAND = {
    'J4': 'Thonkiconn PJ398SM (Thonk, Tayda, Befaco)', 'J5': 'Thonkiconn PJ398SM', 'J6': 'Thonkiconn PJ398SM',
    'J7': 'Thonkiconn PJ398SM', 'J8': 'Thonkiconn PJ366ST (stereo)', 'J9': 'Thonkiconn PJ366ST (stereo)',
    'SW1': '6x6 mm tactile switch, 13 mm tall (e.g. LCSC C2837523 KH-6X6X13H)',
    'D8': '5 mm diffused RGB LED, common anode, pinout R-A-G-B',
    'J1': '2x5 shrouded box header, 2.54 mm (JLCPCB can fit it as a THT part instead)',
}


def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL)


def gerbers(pcb, out, layers, name):
    tmp = os.path.join(out, 'gerber')
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    run('kicad-cli', 'pcb', 'export', 'gerbers', '--ev', '--subtract-soldermask', '-l', ','.join(layers), '-o', tmp + '/', pcb)
    run('kicad-cli', 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th',
        '--generate-map', '--map-format', 'gerberx2', '-o', tmp + '/', pcb)
    z = os.path.join(out, name + '-gerbers.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
        for fn in sorted(os.listdir(tmp)):
            f.write(os.path.join(tmp, fn), fn)
    shutil.rmtree(tmp)
    return z


def fpkey(fp):
    return fp.split(':')[-1]


def lcsc_for(value, fp):
    for (v, f), c in LCSC.items():
        if v == value and fpkey(fp).startswith(f):
            return c
    return None


def main_board():
    out = os.path.join(FAB, 'main')
    os.makedirs(out, exist_ok=True)
    pcb = os.path.join(HW, 'kicad', 'widi-module.kicad_pcb')
    gerbers(pcb, out, ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu', 'F.Mask', 'B.Mask', 'F.Paste', 'B.Paste',
                       'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts'], 'widi-module-main')
    # parts list from the schematic netlist
    net = os.path.join(out, 'widi.net')
    run('kicad-cli', 'sch', 'export', 'netlist', '-o', net, os.path.join(HW, 'kicad', 'widi-module.kicad_sch'))
    s = open(net).read()
    os.remove(net)
    comps = []
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)(.*?)\(libsource', s, re.S):
        fp = re.search(r'\(footprint "([^"]*)"', m.group(3))
        if fp:
            comps.append((m.group(1), m.group(2), fp.group(1)))
    groups = {}
    missing = []
    for ref, value, fp in comps:
        if ref in HAND:
            continue
        c = lcsc_for(value, fp)
        if c is None:
            missing.append(ref)
        groups.setdefault((value, fpkey(fp), c or ''), []).append(ref)
    if missing:
        raise SystemExit('no LCSC mapping for ' + ', '.join(missing))
    nat = lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))
    with open(os.path.join(out, 'widi-module-bom-jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN'])
        for (value, fp, c), refs in sorted(groups.items(), key=lambda kv: nat(sorted(kv[1], key=nat)[0])):
            w.writerow([value, ','.join(sorted(refs, key=nat)), fp, c, MPN.get(value, '')])
    with open(os.path.join(out, 'widi-module-hand-solder.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Part'])
        for ref in sorted(HAND, key=nat):
            w.writerow([ref, HAND[ref]])
    # placement (CPL) in JLCPCB's column format
    pos = os.path.join(out, 'pos.csv')
    run('kicad-cli', 'pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', '-o', pos, pcb)
    rows = list(csv.DictReader(open(pos)))
    os.remove(pos)
    with open(os.path.join(out, 'widi-module-cpl-jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for r in sorted(rows, key=lambda r: nat(r['Ref'])):
            if r['Ref'] in HAND:
                continue
            w.writerow([r['Ref'], r['PosX'] + 'mm', r['PosY'] + 'mm',
                        'Top' if r['Side'] == 'top' else 'Bottom', r['Rot']])


def panel():
    out = os.path.join(FAB, 'panel')
    os.makedirs(out, exist_ok=True)
    gerbers(os.path.join(HW, 'panel', 'widi-panel.kicad_pcb'), out,
            ['F.Cu', 'B.Cu', 'F.Mask', 'B.Mask', 'F.Silkscreen', 'Edge.Cuts'], 'widi-module-panel')


if __name__ == '__main__':
    main_board()
    panel()
    print('fab files in', os.path.abspath(FAB))
