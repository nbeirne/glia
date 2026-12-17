"""Panel geometry shared by the panel and both boards (4HP, two-board build).

Coordinates are panel coordinates in mm, seen from the front: x = 0..20 from the left edge,
y = 0..128.5 from the top edge.
"""

W, H = 20.0, 128.5                 # 4HP Eurorack panel (Doepfer A-100: 20.0 x 128.5 mm)

# Both boards sit parallel to the panel, between the rails.
BX0, BX1 = 0.6, 19.4
UI_Y0, UI_Y1 = 17.0, 118.3         # UI board: jacks, encoder, LED
LOGIC_Y0, LOGIC_Y1 = 15.25, 118.3  # logic board: ESP32-S3-MINI antenna hangs over its top edge

# ESP32-S3-MINI-1 footprint origin (module on the back of the logic board). Its 4.5 mm antenna
# section overhangs the top edge, below the top rail and above the UI board.
ESP = (10.0, 20.5)

ENCODER = (10.0, 26.0)             # shaft centre
LED = (16.2, 33.0)                 # 3 mm RGB LED
COL_X = (5.0, 15.0)                # two jack columns, 10 mm apart
ROW_Y = [43.5 + 13.7 * k for k in range(6)]
JACKS = {
    'J8': (COL_X[0], ROW_Y[0]), 'J9': (COL_X[1], ROW_Y[0]),    # MIDI IN / MIDI OUT
    'J12': (COL_X[0], ROW_Y[1]), 'J13': (COL_X[1], ROW_Y[1]),  # IN 1 / IN 2
    'J14': (COL_X[0], ROW_Y[2]), 'J15': (COL_X[1], ROW_Y[2]),  # IN 3 / IN 4
    'J4': (COL_X[0], ROW_Y[3]), 'J5': (COL_X[1], ROW_Y[3]),    # CV 1 / CV 2
    'J6': (COL_X[0], ROW_Y[4]), 'J7': (COL_X[1], ROW_Y[4]),    # CV 3 / CV 4
    'J10': (COL_X[0], ROW_Y[5]), 'J11': (COL_X[1], ROW_Y[5]),  # CV 5 / CV 6
}
# Panel labels (Nick: IN1, OUT1, ...). IN3/IN4 move to the 2HP expander.
LABELS = {'J8': 'MIDI IN', 'J9': 'MIDI OUT', 'J12': 'IN1', 'J13': 'IN2',
          'J4': 'OUT1', 'J5': 'OUT2', 'J6': 'OUT3', 'J7': 'OUT4', 'J10': 'OUT5', 'J11': 'OUT6'}

# Board-to-board headers: one column at x = 10 between the jack columns, pin 1 at the top.
B2B_X = 10.0
B2B_Y = (40.0, 76.0)               # pin 1 of the upper (P1/J20) and lower (P2/J21) header
