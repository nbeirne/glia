#!/usr/bin/env python3
"""Build the widi-module main board (kicad/widi-module.kicad_pcb) from the schematic netlist.

Coordinates are panel coordinates in mm, seen from the front: x = 0..30 from the
left edge of the 6HP panel, y = 0..128.5 from its top edge. The jacks, button and
LED sit on the front (F) side facing the panel; every SMD part and the power
header are on the back (B) side, so assembly is single-sided.

Usage (KiCad 7+ Python):
    kicad-cli sch export netlist -o /tmp/widi.net kicad/widi-module.kicad_sch
    python3 tools/gen_pcb.py /tmp/widi.net            # place + export DSN for Freerouting
    python3 tools/gen_pcb.py /tmp/widi.net routed.ses # place + import the routed session
"""
import os
import sys
import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from pcb_common import MM, vec, parse_netlist, load_fp, rect_outline, zone, fill_zones, text  # noqa: E402
from ses_import import import_ses  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.join(HERE, '..', 'kicad')
OUT = os.path.join(KDIR, 'widi-module.kicad_pcb')
LIBS = {'widi': os.path.join(KDIR, 'widi.pretty')}

# Board outline: 28 x 100 mm, fits between the rails behind a 6HP panel.
BX0, BX1 = 1.0, 29.0
BY0, BY1 = 18.3, 118.3
# ESP32-S3-WROOM-1 on the back with its antenna sticking 6.5 mm over the top edge.
ESP = (15.0, 24.5)

# Panel positions (shared with gen_panel.py)
# Five evenly spaced rows (pitch 15.78 mm): button/LED, MIDI, CV1/2, CV3/4, CV5/6, on two columns.
# The top row is as high as the button pins can go without touching the ESP32 module's pads
# (the module covers the back of the board down to y = 37.75); the bottom row stops just above
# the USB-C shell pins.
ROW_Y = [41.4 + 15.78 * k for k in range(5)]
COL_X = (7.75, 22.25)
JACKS = {  # ref: (x, y) socket centre
    'J8': (COL_X[0], ROW_Y[1]),   # MIDI IN
    'J9': (COL_X[1], ROW_Y[1]),   # MIDI OUT
    'J4': (COL_X[0], ROW_Y[2]),   # CV1
    'J5': (COL_X[1], ROW_Y[2]),   # CV2
    'J6': (COL_X[0], ROW_Y[3]),   # CV3
    'J7': (COL_X[1], ROW_Y[3]),   # CV4
    'J10': (COL_X[0], ROW_Y[4]),  # CV5
    'J11': (COL_X[1], ROW_Y[4]),  # CV6
}
BUTTON = (COL_X[0], ROW_Y[0])
LED = (COL_X[1], ROW_Y[0])

POWER_NETS = ['GND', '+12V', '-12V', '+3V3', '+5VA', 'VBUS', '/Power/BUS_P1', '/Power/BUS_P10',
              '/Power/VIN_BUCK', '/Power/BUCK_SW']

# 2 copper layers: B.Cu carries the parts and most tracks, F.Cu (only the jack, button and
# LED pins live there) is mostly a ground pour. Ground is routed like any other net and
# both sides are then flooded with ground.
COPPER = 2
CU_LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu] if COPPER == 2 else [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]

F, B = 'F', 'B'
# ref: (x, y, rotation_deg, side)
PLACE = {
    'U4': (ESP[0], ESP[1], 0, B),
    'SW1': (BUTTON[0] - 3.25, BUTTON[1] - 2.25, 0, F),
    'D8': (LED[0] - 1.905, LED[1], 0, F),
    **{r: (x, y, 0, F) for r, (x, y) in JACKS.items()},
    # ESP32 support (right strip next to pins 1-3)
    'C16': (25.7, 21.2, 90, B), 'R1': (25.7, 24.4, 90, B), 'C17': (25.7, 27.6, 90, B),
    'C15': (27.8, 24.0, 90, B), 'R54': (3.3, 28.0, 90, B),
    # 3.3 V buck: regulator between the button pins, caps in the left strip
    'C7': (3.3, 34.0, 90, B), 'C5': (2.3, 41.3, 90, B), 'U1': (7.75, 40.3, 0, B), 'C6': (7.75, 43.7, 0, B),
    'L1': (3.6, 49.6, 90, B), 'C8': (3.3, 55.0, 90, B),
    'D5': (13.4, 40.4, 90, B), 'D6': (15.8, 40.4, 90, B),
    # LED drivers, right strip
    'Q1': (26.7, 40.0, 90, B), 'Q2': (26.7, 43.9, 90, B), 'Q3': (26.7, 47.8, 90, B),
    'R55': (26.5, 51.0, 0, B), 'R56': (26.5, 53.0, 0, B), 'R57': (26.5, 55.0, 0, B),
    # MIDI
    'U9': (15.0, 50.5, 0, B), 'D7': (2.4, 60.0, 90, B), 'R50': (5.0, 59.8, 90, B),
    'R51': (25.3, 58.0, 90, B), 'C40': (27.7, 58.0, 90, B),
    'R52': (25.3, 61.2, 90, B), 'R53': (27.7, 61.2, 90, B),
    # DAC, level shifter, op-amps down the middle
    'U6': (11.9, 59.8, 90, B), 'U10': (18.1, 59.8, 90, B),
    'C18': (10.4, 65.0, 0, B), 'C19': (13.5, 65.0, 0, B), 'C20': (18.1, 65.0, 0, B),
    'U7': (15.0, 70.4, 90, B), 'C21': (9.6, 70.4, 90, B), 'C22': (20.4, 70.4, 90, B),
    'C23': (20.4, 74.5, 90, B),
    'U8': (15.0, 78.6, 90, B), 'C24': (9.6, 78.6, 90, B), 'C25': (20.4, 78.6, 90, B),
    # Output channels in the side strips: left CV5, CV1, CV3; right CV6, CV2, CV4
    **{ref: (x, y0 + dy, 90, B)
       for (xa, xb, y0, (ro, rf, cf, ri)) in (
           (2.3, 4.7, 64.4, ('R61', 'R62', 'C34', 'R63')),
           (2.3, 4.7, 70.8, ('R11', 'R12', 'C30', 'R13')),
           (2.3, 4.7, 77.2, ('R31', 'R32', 'C32', 'R33')),
           (25.3, 27.7, 64.4, ('R71', 'R72', 'C35', 'R73')),
           (25.3, 27.7, 70.8, ('R21', 'R22', 'C31', 'R23')),
           (25.3, 27.7, 77.2, ('R41', 'R42', 'C33', 'R43')))
       for ref, x, dy in ((ro, xa, 0), (rf, xb, 0), (cf, xa, 3.2), (ri, xb, 3.2))},
    # Power entry: header in the middle, steering diodes and bulk caps either side
    'J1': (16.27, 88.2, 0, B),
    'D1': (2.4, 85.0, 90, B), 'D2': (4.9, 85.0, 90, B), 'D3': (25.1, 85.0, 90, B), 'D4': (27.6, 85.0, 90, B),
    'C26': (2.4, 90.3, 90, B), 'C1': (4.9, 90.3, 90, B), 'C2': (25.1, 90.3, 90, B), 'C27': (27.6, 90.3, 90, B),
    'C3': (2.3, 94.6, 90, B), 'C4': (27.7, 94.6, 90, B),
    # Analog 5 V, bottom left
    'U3': (3.8, 99.8, 0, B), 'C12': (2.3, 104.2, 90, B), 'C13': (4.9, 104.4, 90, B), 'C14': (2.3, 107.6, 90, B),
    # USB-C on the bottom edge
    'J3': (15.0, 115.2, 0, B), 'R2': (2.3, 114.1, 90, B), 'R3': (26.0, 116.9, 0, B),
}


def dsn_power_class(path):
    """Move the power nets into the DSN 'Power' class so Freerouting routes them 0.4 mm wide."""
    import re
    s = open(path).read()
    q = lambda n: '"%s"' % n if re.search(r'[\s&()"]', n) or n[0] in '+-/' and ' ' in n else n
    m = re.search(r'\(class kicad_default ""(.*?)\(circuit', s, re.S)
    names = m.group(1)
    for n in POWER_NETS:
        names = re.sub(r'(?<=[\s])' + re.escape(q(n)) + r'(?=[\s])', '', names, count=1)
    s = s[:m.start(1)] + names + s[m.end(1):]
    s = s.replace('(class Power\n', '(class Power ' + ' '.join(q(n) for n in (POWER_NETS[1:] if COPPER == 4 else POWER_NETS)) + '\n', 1)
    # 4 layers: ground needs no routing, every ground pad has a fan-out via into the In1 plane.
    # 2 layers: ground is routed (fan-out vias reach the F.Cu ground pour).
    open(path, 'w').write(s)


def set_project_netclasses(pro):
    import json
    d = json.load(open(pro))
    d['net_settings']['netclass_patterns'] = [{'netclass': 'Power', 'pattern': n} for n in POWER_NETS]
    for c in d['net_settings']['classes']:
        # Freerouting keeps a hair over the class clearance; KiCad checks against 0.13 mm,
        # still well inside JLCPCB's 4-layer limits (0.09 mm).
        c['clearance'] = 0.13
        if c['name'] == 'Power':
            c['track_width'] = 0.3
    json.dump(d, open(pro, 'w'), indent=2)


def fanout_gnd(board, gnd):
    """Give every SMD ground pad a short track and a via to the ground plane (In1 on 4 layers,
    the F.Cu pour on 2 layers)."""
    import math
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    vias = [v for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
    holes = [p for p in pads if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
    VR, CL = MM(0.3), MM(0.2)
    # Footprint keep-outs (the jack footprints forbid vias under the socket body)
    keepouts = [z for fp in board.GetFootprints() for z in fp.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]

    def ok_point(pt, rad, layers, own):
        for p in pads:
            if p is own or p.GetNetCode() == gnd.GetNetCode() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                continue
            for l in layers:
                if p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(pt, rad + CL):
                    return False
        return True

    added = 0
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetCode() != gnd.GetNetCode() or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if fp.GetReference() == 'U4' and pad.GetNumber() == '41':
                continue
            layer = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
            c = pad.GetPosition()
            half = max(pad.GetSize().x, pad.GetSize().y) / 2
            best = None
            for dist in [half + MM(0.55) + MM(0.2) * k for k in range(8)]:
                for ang in range(0, 360, 30):
                    a = math.radians(ang)
                    v = pcbnew.VECTOR2I(int(c.x + dist * math.cos(a)), int(c.y + dist * math.sin(a)))
                    if not (MM(BX0 + 0.7) < v.x < MM(BX1 - 0.7) and MM(BY0 + 0.9) < v.y < MM(BY1 - 0.7)):
                        continue
                    if not ok_point(v, VR, (pcbnew.F_Cu, pcbnew.B_Cu), pad):
                        continue
                    if any(z.Outline().Collide(v, VR + MM(0.1)) for z in keepouts):
                        continue
                    if any((v - o.GetPosition()).EuclideanNorm() < VR * 2 + CL for o in vias):
                        continue
                    if any((v - h.GetPosition()).EuclideanNorm() < VR + h.GetDrillSize().x / 2 + MM(0.25) for h in holes):
                        continue
                    steps = 6
                    if not all(ok_point(pcbnew.VECTOR2I(int(c.x + (v.x - c.x) * k / steps), int(c.y + (v.y - c.y) * k / steps)),
                                        MM(0.2), (layer,), pad) for k in range(1, steps)):
                        continue
                    best = v
                    break
                if best:
                    break
            if not best:
                print('no fanout for', fp.GetReference(), pad.GetNumber())
                continue
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(c); t.SetEnd(best); t.SetWidth(MM(0.4)); t.SetLayer(layer); t.SetNet(gnd)
            board.Add(t)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(best); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetNet(gnd)
            board.Add(v); vias.append(v); added += 1
    print('ground fanout vias:', added)


def build(netfile, ses=None):
    comps, nets = parse_netlist(netfile)
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(COPPER)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(1.6))
    ds.m_MinClearance = MM(0.13)
    ds.m_TrackMinWidth = MM(0.15)
    ds.m_ViasMinSize = MM(0.6)
    ds.m_MinThroughDrill = MM(0.3)
    ds.m_ViasMinAnnularWidth = MM(0.13)
    ds.m_CopperEdgeClearance = MM(0.25)
    ds.m_HoleClearance = MM(0.18)
    ns = ds.m_NetSettings
    dflt = ns.m_DefaultNetClass
    dflt.SetClearance(MM(0.15)); dflt.SetTrackWidth(MM(0.15))
    dflt.SetViaDiameter(MM(0.6)); dflt.SetViaDrill(MM(0.3))
    pwr = pcbnew.NETCLASS('Power')
    pwr.SetClearance(MM(0.15)); pwr.SetTrackWidth(MM(0.3))
    pwr.SetViaDiameter(MM(0.7)); pwr.SetViaDrill(MM(0.35))
    ns.m_NetClasses['Power'] = pwr

    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    pinnet = {(r, p): n for n, nodes in nets.items() for r, p in nodes}

    unplaced = 0
    for ref in sorted(comps, key=lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0))):
        value, fpid = comps[ref]
        if not fpid:
            continue
        fp = load_fp(LIBS, fpid)
        fp.SetReference(ref)
        fp.SetValue(value)
        if ref == 'U4':
            # Drop the module's 0.2 mm thermal vias (stitching vias are added below) and its
            # library keep-out, which assumes a much wider board. Our own keep-out is added later.
            for pad in list(fp.Pads()):
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    fp.Remove(pad)
            for z in list(fp.Zones()):
                fp.Remove(z)
        if fpid.startswith('LED_THT:') or 'LED_D3.0mm' in fpid:
            for pad in fp.Pads():
                pad.SetDrillSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        board.Add(fp)
        if ref in PLACE:
            x, y, rot, side = PLACE[ref]
        else:
            x, y, rot, side = 40 + (unplaced % 6) * 9, 20 + (unplaced // 6) * 8, 0, B
            unplaced += 1
        fp.SetPosition(vec(x, y))
        if side == B:
            fp.Flip(fp.GetPosition(), True)
        fp.SetOrientationDegrees(rot if side == F else (rot + 180) % 360)
        for pad in fp.Pads():
            n = pinnet.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
    print('unplaced:', unplaced)

    rect_outline(board, BX0, BY0, BX1, BY1, r=1.0)

    gnd = netinfo['GND']
    # Stitching vias in the ESP32 ground pad
    for dx in (-0.8, 0.8):
        for dy in (-0.8, 0.8):
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(vec(ESP[0] + 1.5 + dx, ESP[1] + 2.46 + dy))
            v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetNet(gnd)
            board.Add(v)
    fanout_gnd(board, gnd)
    outline = [(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1)]
    if COPPER == 4:
        board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
        # Solid ground plane on In1; the other copper layers get ground pours after routing.
        zone(board, gnd, pcbnew.In1_Cu, outline, name='GND_In1')
    # Antenna keep-out: no copper pour, tracks or vias along the top edge next to the antenna
    zone(board, None, None, [(BX0, BY0), (BX1, BY0), (BX1, BY0 + 0.6), (BX0, BY0 + 0.6)], keepout=True,
         layers=CU_LAYERS)
    # Thin keep-out ring along the edges so Freerouting keeps tracks 0.35 mm off the edge.
    k = 0.12
    for pts in ([(BX0, BY0), (BX1, BY0), (BX1, BY0 + k), (BX0, BY0 + k)],
                [(BX0, BY1 - k), (BX1, BY1 - k), (BX1, BY1), (BX0, BY1)],
                [(BX0, BY0), (BX0 + k, BY0), (BX0 + k, BY1), (BX0, BY1)],
                [(BX1 - k, BY0), (BX1, BY0), (BX1, BY1), (BX1 - k, BY1)]):
        zone(board, None, None, pts, keepout=True, ko_pour=False,
             layers=CU_LAYERS)
    if ses:
        import_ses(board, ses, netinfo, skip_nets=('GND',) if COPPER == 4 else ())
    return board


def add_ground_pours(board):
    gnd = board.FindNet('GND')
    outline = [(BX0, BY0), (BX1, BY0), (BX1, BY1), (BX0, BY1)]
    for layer in CU_LAYERS:
        if layer != pcbnew.In1_Cu:
            zone(board, gnd, layer, outline, name='GND_' + board.GetLayerName(layer).split('.')[0])
    # Power header and button ground pins: solid connection, tracks crowd their thermal spokes.
    for fp in board.GetFootprints():
        if fp.GetReference() in ('J1', 'SW1'):
            for pad in fp.Pads():
                if pad.GetNetname() == 'GND':
                    pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


if __name__ == '__main__':
    from finish_routes import finish
    ses = sys.argv[2] if len(sys.argv) > 2 else None
    b = build(sys.argv[1], ses)
    b.Save(OUT)
    b = pcbnew.LoadBoard(OUT)  # the pcbnew API is only reliable on a board loaded from disk
    if ses:
        finish(b)  # join anything Freerouting left open
    # DSN for Freerouting (a routed board can be fed back in to finish leftover connections)
    dsn = os.path.splitext(OUT)[0] + '.dsn'
    pcbnew.ExportSpecctraDSN(b, dsn)
    dsn_power_class(dsn)
    print('exported', dsn)
    if ses:
        add_ground_pours(b)
        fill_zones(b)
    b.Save(OUT)
    print('saved', OUT)
    set_project_netclasses(os.path.splitext(OUT)[0] + '.kicad_pro')
