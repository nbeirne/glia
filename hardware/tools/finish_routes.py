"""Finish the odd connection Freerouting leaves open with a small grid maze router.

Works on a loaded pcbnew BOARD: finds nets whose pads are split into islands and joins
the two closest pads with 0.15 mm tracks on the routing layers plus vias, keeping
0.15 mm clearance to all other copper. Meant for one or two leftovers, not a full router.
"""
import heapq
import itertools
import pcbnew

GRID = 100000           # 0.1 mm in nm
TRACK_W = 150000
CLR = 150000
VIA_D, VIA_DRILL = 600000, 300000
LAYERS = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
ALL_CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)


def _set_layers(board):
    global LAYERS, ALL_CU
    if board.GetCopperLayerCount() == 2:
        LAYERS = ALL_CU = (pcbnew.F_Cu, pcbnew.B_Cu)
VIA_COST = 40


def _islands(board, net):
    pads = [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetCode() == net.GetNetCode()]
    items = [t for t in board.GetTracks() if t.GetNetCode() == net.GetNetCode()] + pads
    par = list(range(len(items)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i

    def layers(o):
        if o.Type() == pcbnew.PCB_VIA_T:
            return set(ALL_CU)
        if o.Type() == pcbnew.PCB_TRACE_T:
            return {o.GetLayer()}
        return {l for l in ALL_CU if o.IsOnLayer(l)}

    for i, j in itertools.combinations(range(len(items)), 2):
        a, b = items[i], items[j]
        for l in layers(a) & layers(b):
            sa, sb = a.GetEffectiveShape(l), b.GetEffectiveShape(l)
            if sa.Collide(sb, 0):
                par[find(i)] = find(j)
                break
    groups = {}
    for i, o in enumerate(items):
        groups.setdefault(find(i), []).append(o)
    return list(groups.values())


def _route(board, net, src, dst, margin=8000000):
    xs = [p.GetPosition().x for p in src + dst]
    ys = [p.GetPosition().y for p in src + dst]
    x0, y0 = min(xs) - margin, min(ys) - margin
    nx, ny = (max(xs) + margin - x0) // GRID + 1, (max(ys) + margin - y0) // GRID + 1
    edge = board.GetBoardEdgesBoundingBox()
    cell = lambda i, j: pcbnew.VECTOR2I(x0 + i * GRID, y0 + j * GRID)
    others = [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetCode() != net.GetNetCode()]
    others += [t for t in board.GetTracks() if t.GetNetCode() != net.GetNetCode()]
    blocked = {l: set() for l in LAYERS}
    vblocked = set()
    for o in others:
        bb = o.GetBoundingBox()
        r = CLR + VIA_D // 2 + GRID
        i0, i1 = max(0, (bb.GetLeft() - r - x0) // GRID), min(nx - 1, (bb.GetRight() + r - x0) // GRID)
        j0, j1 = max(0, (bb.GetTop() - r - y0) // GRID), min(ny - 1, (bb.GetBottom() + r - y0) // GRID)
        if i0 > i1 or j0 > j1:
            continue
        for l in ALL_CU:
            if o.Type() == pcbnew.PCB_TRACE_T and o.GetLayer() != l:
                continue
            if o.Type() != pcbnew.PCB_TRACE_T and not o.IsOnLayer(l) and o.Type() != pcbnew.PCB_VIA_T:
                continue
            if o.Type() == pcbnew.PCB_PAD_T and o.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pass
            sh = o.GetEffectiveShape(l)
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    p = cell(i, j)
                    if l in blocked and (i, j) not in blocked[l] and sh.Collide(p, CLR + TRACK_W // 2):
                        blocked[l].add((i, j))
                    if (i, j) not in vblocked and sh.Collide(p, CLR + VIA_D // 2):
                        vblocked.add((i, j))
    # keep away from the board edge
    for i in range(nx):
        for j in range(ny):
            p = cell(i, j)
            if not (edge.GetLeft() + 400000 < p.x < edge.GetRight() - 400000 and
                    edge.GetTop() + 400000 < p.y < edge.GetBottom() - 400000):
                for l in LAYERS:
                    blocked[l].add((i, j))
                vblocked.add((i, j))

    def pad_cells(pads):
        out = set()
        for p in pads:
            for l in LAYERS:
                if not p.IsOnLayer(l):
                    continue
                sh = p.GetEffectiveShape(l)
                bb = p.GetBoundingBox()
                for i in range((bb.GetLeft() - x0) // GRID, (bb.GetRight() - x0) // GRID + 1):
                    for j in range((bb.GetTop() - y0) // GRID, (bb.GetBottom() - y0) // GRID + 1):
                        if sh.Collide(cell(i, j), -TRACK_W // 2):
                            out.add((l, i, j))
        return out

    S, T = pad_cells(src), pad_cells(dst)
    if not S or not T:
        return False
    tx = sum(i for _, i, _ in T) / len(T); ty = sum(j for _, _, j in T) / len(T)
    h = lambda i, j: abs(i - tx) + abs(j - ty)
    openq = [(h(i, j), 0, (l, i, j)) for l, i, j in S]
    heapq.heapify(openq)
    came = {s: None for s in S}
    gcost = {s: 0 for s in S}
    end = None
    while openq:
        _, g, cur = heapq.heappop(openq)
        if cur in T:
            end = cur; break
        if g > gcost.get(cur, 1e18):
            continue
        l, i, j = cur
        nbrs = []
        for di, dj, c in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
                          (1, 1, 1.42), (1, -1, 1.42), (-1, 1, 1.42), (-1, -1, 1.42)):
            ni, nj = i + di, j + dj
            if 0 <= ni < nx and 0 <= nj < ny and ((ni, nj) not in blocked[l] or (l, ni, nj) in T):
                nbrs.append(((l, ni, nj), c))
        if (i, j) not in vblocked:
            for l2 in LAYERS:
                if l2 != l and ((i, j) not in blocked[l2] or (l2, i, j) in T):
                    nbrs.append(((l2, i, j), VIA_COST))
        for n, c in nbrs:
            ng = g + c
            if ng < gcost.get(n, 1e18):
                gcost[n] = ng; came[n] = cur
                heapq.heappush(openq, (ng + h(n[1], n[2]), ng, n))
    if not end:
        return False
    path = []
    n = end
    while n is not None:
        path.append(n); n = came[n]
    path.reverse()
    # emit straight runs as tracks, layer changes as vias
    run = [path[0]]
    def flush(run):
        if len(run) < 2:
            return
        pts = [run[0]]
        for a, b, c in zip(run, run[1:], run[2:]):
            if (b[1] - a[1], b[2] - a[2]) != (c[1] - b[1], c[2] - b[2]):
                pts.append(b)
        pts.append(run[-1])
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(cell(a[1], a[2])); t.SetEnd(cell(b[1], b[2]))
            t.SetLayer(a[0]); t.SetWidth(TRACK_W); t.SetNet(net)
            board.Add(t)
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            flush(run)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(cell(a[1], a[2])); v.SetWidth(VIA_D); v.SetDrill(VIA_DRILL); v.SetNet(net)
            board.Add(v)
            run = [b]
        else:
            run.append(b)
    flush(run)
    return True


def finish(board, skip=()):
    _set_layers(board)
    done = 0
    nets = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() > 0:
                nets[p.GetNetCode()] = p.GetNet()
    for net in nets.values():
        name = net.GetNetname()
        if not name or name in skip or name.startswith('unconnected'):
            continue
        for _ in range(4):
            groups = _islands(board, net)
            if len(groups) < 2:
                break
            pads = [[o for o in g if o.Type() == pcbnew.PCB_PAD_T] for g in groups]
            pads = [p for p in pads if p]
            if len(pads) < 2:
                break
            a, b = min(((x, y) for x, y in itertools.combinations(range(len(pads)), 2)),
                       key=lambda xy: min((p.GetPosition() - q.GetPosition()).EuclideanNorm()
                                          for p in pads[xy[0]] for q in pads[xy[1]]))
            ok = _route(board, net, pads[a], pads[b])
            print(f'finish_routes: {name}: {"routed" if ok else "FAILED"}')
            if not ok:
                break
            done += 1
    return done
