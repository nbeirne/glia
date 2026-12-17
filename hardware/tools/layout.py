"""Panel geometry shared by the panel and both boards (4HP, two-board build, rev 0.4).

Coordinates are panel coordinates in mm, seen from the front: x = 0..20 from the left edge,
y = 0..128.5 from the top edge.

Front panel, top to bottom: encoder with the LED to its right, then three sections:
    USB-C | MIDI IN  (hatched band), IN1 | IN2, OUT1 | OUT2, OUT3 | OUT4, OUT5 | OUT6
"""

W, H = 20.0, 128.5                 # 4HP Eurorack panel (Doepfer A-100: 20.0 x 128.5 mm)
MOUNT_X = 7.5                      # single mounting slot top and bottom (Doepfer 4HP)

# Both boards sit parallel to the panel, between the rails.
BX0, BX1 = 0.6, 19.4
UI_Y0, UI_Y1 = 17.0, 118.3         # UI board: jacks, encoder, LED, USB-C
LOGIC_Y0, LOGIC_Y1 = 15.25, 118.3  # logic board: ESP32-S3-MINI antenna hangs over its top edge

# ESP32-S3-MINI-1 footprint origin (module on the back of the logic board). Its 4.5 mm antenna
# section overhangs the top edge, below the top rail and beside the UI board's top edge.
ESP = (10.0, 20.5)

COL_X = (5.0, 15.0)                # two jack columns, 10 mm apart
ENCODER = (8.0, 26.0)              # shaft centre
LED = (16.8, 26.0)                 # 3 mm RGB LED, right of the encoder (leads vertical)
P = 16.0                           # jack row pitch
ROW_Y = [112.0 - P * (4 - k) for k in range(5)]   # 48, 64, 80, 96, 112 (bottom rail limit)
IO_GAP = 3.0                       # striped band: equal space above the labels and below the USB-C slot
ROW_Y[0] = ROW_Y[1] - 9.5 - 4.7 - IO_GAP   # 46.8: band bottom stays 9.5 above IN1/IN2
USB = (COL_X[0], ROW_Y[0])         # vertical USB-C receptacle, long axis vertical
JACKS = {
    'J8': (COL_X[1], ROW_Y[0]),                                # MIDI IN (USB-C to its left)
    'J12': (COL_X[0], ROW_Y[1]), 'J13': (COL_X[1], ROW_Y[1]),  # IN1 / IN2
    'J4': (COL_X[0], ROW_Y[2]), 'J5': (COL_X[1], ROW_Y[2]),    # OUT1 / OUT2
    'J6': (COL_X[0], ROW_Y[3]), 'J7': (COL_X[1], ROW_Y[3]),    # OUT3 / OUT4
    'J10': (COL_X[0], ROW_Y[4]), 'J11': (COL_X[1], ROW_Y[4]),  # OUT5 / OUT6
}
# Panel sections (y ranges): MIDI/USB band (hatched), inputs, outputs
# io band: the same IO_GAP above the labels' top (label centre 6.2 above the row, 0.7 half-height)
# as below the USB-C slot's bottom (4.7 below the row)
SECTIONS = {'io': (ROW_Y[0] - 6.9 - IO_GAP, ROW_Y[0] + 4.7 + IO_GAP),
             'in': (ROW_Y[1] - 9.5, ROW_Y[1] + 6.5),
            'out': (ROW_Y[2] - 8.0, ROW_Y[4] + 8.0)}
# Panel labels (Nick: IN1, OUT1, ...).
LABELS = {'J8': 'MIDI IN', 'J3': 'USB', 'J12': 'IN1', 'J13': 'IN2',
          'J4': 'OUT1', 'J5': 'OUT2', 'J6': 'OUT3', 'J7': 'OUT4', 'J10': 'OUT5', 'J11': 'OUT6'}

# Board-to-board headers: one column at x = 10 between the jack columns, pin 1 at the top,
# 2.54 mm pitch running on from the upper header into the lower one. Pin 1 is chosen so that a
# left-hand SMD leg (even pins) of the UI-board header sits level with the USB-C receptacle
# centre, which keeps the legs clear of the receptacle's shell slots.
B2B_X = 10.0
B2B_P1 = USB[1] - 2.54             # 45.46
B2B_Y = (B2B_P1, B2B_P1 + 2.54 * 14)
