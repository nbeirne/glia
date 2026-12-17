#!/usr/bin/env python3
"""Build the 6HP front panel as a PCB (panel/widi-panel.kicad_pcb).

FR4 1.6 mm, white solder mask, black silkscreen, ENIG. Coordinates match
gen_pcb.py: x = 0..30 mm from the left edge, y = 0..128.5 mm from the top.
The only copper is the exposed rings around the jacks, well below the ESP32 antenna,
so the panel does not shield it.
"""
import os
import sys
import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from pcb_common import MM, vec, rect_outline, circle, text  # noqa: E402
from gen_pcb import JACKS, BUTTON, LED  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'panel', 'widi-panel.kicad_pcb')

W, H = 30.0, 128.5            # 6HP Eurorack panel (Doepfer A-100: 30.0 x 128.5 mm)
HOLE_X = (7.5, 7.5 + 3 * 5.08)  # rail screw positions for 6HP
HOLE_Y = (3.0, H - 3.0)
JACK_HOLE = 6.2               # Thonkiconn PJ398SM / PJ366ST bushing is 6 mm
BUTTON_HOLE = 4.2             # 6 x 6 mm tactile switch, 3.5 mm round plunger
LED_HOLE = 3.2                # 3 mm LED
LABELS = {'J8': 'MIDI IN', 'J9': 'MIDI OUT', 'J4': 'CV 1', 'J5': 'CV 2', 'J6': 'CV 3', 'J7': 'CV 4',
          'J10': 'CV 5', 'J11': 'CV 6'}


def npth(board, x, y, d, slot=0.0):
    """Non-plated hole (or horizontal slot) via a one-pad footprint."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference('H')
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    pad = pcbnew.PAD(fp)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
    pad.SetLayerSet(ls)
    if slot:
        pad.SetShape(pcbnew.PAD_SHAPE_OVAL)
        pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
        pad.SetSize(pcbnew.VECTOR2I(MM(d + slot), MM(d)))
        pad.SetDrillSize(pcbnew.VECTOR2I(MM(d + slot), MM(d)))
    else:
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(pcbnew.VECTOR2I(MM(d), MM(d)))
        pad.SetDrillSize(pcbnew.VECTOR2I(MM(d), MM(d)))
    fp.Add(pad)
    board.Add(fp)
    fp.SetPosition(vec(x, y))
    return fp


def ring(board, x, y, d_in, d_out):
    """Exposed (ENIG) copper ring around a hole on the front, drawn as a thick circle."""
    w = (d_out - d_in) / 2
    for layer in (pcbnew.F_Cu, pcbnew.F_Mask):
        circle(board, x, y, (d_in + d_out) / 2, layer, width=w)


def build():
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(2)
    rect_outline(board, 0, 0, W, H, r=0.5)
    for x in HOLE_X:
        for y in HOLE_Y:
            npth(board, x, y, 3.2, slot=2.0)

    title_y = 14.0
    text(board, 'widi', W / 2, title_y, 5.0, thick=0.9, bold=True)
    text(board, 'BLE MIDI  >  CV', W / 2, title_y + 6.0, 1.6, thick=0.25)
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetStart(vec(4, title_y + 8.5)); seg.SetEnd(vec(W - 4, title_y + 8.5))
    seg.SetLayer(pcbnew.F_SilkS); seg.SetWidth(MM(0.2))
    board.Add(seg)

    npth(board, *BUTTON, BUTTON_HOLE)
    circle(board, *BUTTON, BUTTON_HOLE + 1.6, pcbnew.F_SilkS, width=0.25)
    text(board, 'PAIR', BUTTON[0], BUTTON[1] - 5.6, 1.5, thick=0.25)
    npth(board, *LED, LED_HOLE)
    text(board, 'LINK', LED[0], LED[1] - 5.6, 1.5, thick=0.25)

    for ref, (x, y) in JACKS.items():
        npth(board, x, y, JACK_HOLE)
        ring(board, x, y, JACK_HOLE + 0.4, JACK_HOLE + 2.4)
        text(board, LABELS[ref], x, y - 6.6, 1.5, thick=0.25)
    text(board, 'TRS type A', W / 2, JACKS['J8'][1] + 6.0, 1.0, thick=0.18)
    text(board, '-5..+10V', W / 2, JACKS['J10'][1] + 7.6, 1.1, thick=0.2)
    text(board, 'rev 0.3', W / 2, H - 7.5, 1.0, thick=0.15)
    return board


if __name__ == '__main__':
    b = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    b.Save(OUT)
    print('saved', OUT)
