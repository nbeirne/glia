"""Minimal Specctra session (.ses) importer: adds Freerouting's tracks and vias to a pcbnew BOARD.

KiCad's own ImportSpecctraSES() needs the GUI editor, so headless builds use this instead.
"""
import re
import pcbnew


def _tokens(s):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)


def _parse(tokens):
    stack, cur = [], []
    for t in tokens:
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t.strip('"'))
    return cur[0]


def _find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c


def import_ses(board, path, netinfo, skip_nets=('GND',)):
    tree = _parse(_tokens(open(path).read()))
    routes = next(_find(tree, 'routes'))
    res = next(_find(routes, 'resolution'))
    scale = {'um': 1000, 'mil': 25400, 'mm': 1000000}[res[1]] / int(res[2])  # nm per unit
    layers = {board.GetLayerName(l): l for l in range(pcbnew.PCB_LAYER_ID_COUNT)}
    vias = {}
    lib = next(_find(routes, 'library_out'), [])
    for ps in _find(lib, 'padstack'):
        m = re.search(r'_(\d+):(\d+)_um', ps[1])
        vias[ps[1]] = (int(m.group(1)) * 1000, int(m.group(2)) * 1000)
    ntracks = nvias = 0
    via_for_width = {200000: vias.get('Via[0-3]_600:300_um', (600000, 300000)),
                     400000: vias.get('Via[0-3]_700:350_um', (700000, 350000))}
    for net in _find(next(_find(routes, 'network_out')), 'net'):
        if net[1] in skip_nets:
            continue  # already on the board (fixed fan-out wiring is echoed back by Freerouting)
        ni = netinfo[net[1]]
        # Freerouting 2.x writes some vias only as single-point paths on each layer they join.
        dots = {}
        for w in _find(net, 'wire'):
            for p in _find(w, 'path'):
                layer = layers[p[1]]
                width = int(float(p[2]) * scale)
                pts = [(int(float(p[i]) * scale), -int(float(p[i + 1]) * scale)) for i in range(3, len(p) - 1, 2)]
                if len(pts) == 1:
                    dots.setdefault(pts[0], set()).add(layer)
                    dots.setdefault(('w', pts[0]), set()).add(width)
                for a, b in zip(pts, pts[1:]):
                    if a == b:
                        continue
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(pcbnew.VECTOR2I(*a)); t.SetEnd(pcbnew.VECTOR2I(*b))
                    t.SetWidth(width); t.SetLayer(layer); t.SetNet(ni)
                    board.Add(t); ntracks += 1
        have = {(int(float(v[2]) * scale), -int(float(v[3]) * scale)) for v in _find(net, 'via')}
        for pt, ls in dots.items():
            if pt[0] == 'w' or len(ls) < 2 or pt in have:
                continue
            w = max(dots[('w', pt)])
            d, drill = via_for_width.get(w, via_for_width[200000])
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(*pt))
            via.SetWidth(d); via.SetDrill(drill); via.SetNet(ni)
            board.Add(via); nvias += 1
        for v in _find(net, 'via'):
            d, drill = vias[v[1]]
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(int(float(v[2]) * scale), -int(float(v[3]) * scale)))
            via.SetWidth(d); via.SetDrill(drill); via.SetNet(ni)
            board.Add(via); nvias += 1
    print(f'imported {ntracks} track segments, {nvias} vias')
