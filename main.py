"""Optimal 15-puzzle solver: A* guided by additive pattern databases.

The lower bound for a board is its Manhattan distance plus the largest
"extra" over six divisions of the fifteen tiles into three groups of
five.  For one group, the extra is how many more moves of that group's
tiles are needed to bring them home than their Manhattan distance,
minimised over where the blank might be; it is read from a precomputed
table (table.txt, base64 of zlib-compressed bytes, one byte per
arrangement of the group's five tiles).  Three divisions are stored;
each also gives a fourth, fifth and sixth reading through the board's
transpose symmetry, which fixes the blank's home corner.  Every
division's bound never overshoots the true number of moves, so the
maximum is admissible and the A* search below, which reopens a board
whenever it is reached in fewer moves, proves each answer optimal.
"""

import os
import sys
from base64 import b64decode
from heapq import heappop, heappush
from zlib import decompress

NEIGH = (
    (1, 4), (0, 2, 5), (1, 3, 6), (2, 7),
    (0, 5, 8), (1, 4, 6, 9), (2, 5, 7, 10), (3, 6, 11),
    (4, 9, 12), (5, 8, 10, 13), (6, 9, 11, 14), (7, 10, 15),
    (8, 13), (9, 12, 14), (10, 13, 15), (11, 14),
)
PLACE = (65536, 4096, 256, 16, 1)
TRANS = tuple((i % 4) * 4 + i // 4 for i in range(16))
IDENT = tuple(range(16))
MD = [bytes(16)] + [
    bytes(abs(i // 4 - (t - 1) // 4) + abs(i % 4 - (t - 1) % 4) for i in range(16))
    for t in range(1, 16)
]
GOAL = 0
for _i in range(15):
    GOAL |= (_i + 1) << (4 * _i)

# Three stored divisions; each is also read through the transpose.
PARTITIONS = (
    ((1, 2, 5, 6, 9), (3, 4, 7, 8, 12), (10, 11, 13, 14, 15)),
    ((1, 2, 3, 4, 8), (5, 6, 9, 10, 13), (7, 11, 12, 14, 15)),
    ((3, 4, 8, 12, 15), (1, 2, 5, 9, 13), (6, 7, 10, 11, 14)),
)


def build():
    """Load the tables and precompute per-move parameters.

    Returns (tab, param, starts): the decompressed table bytes, a list
    indexed by (tile, blank, next blank) holding everything a move
    changes in each of the six divisions, and per-division data for
    scoring a starting board.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "table.txt"), "rb") as fh:
        tab = decompress(b64decode(fh.read()))
    divisions = []
    table_of = {}
    for part in PARTITIONS:
        divisions.append([(g, g, IDENT) for g in part])
        divisions.append([
            (g, tuple(TRANS[t - 1] + 1 for t in g), TRANS) for g in part
        ])
        for g in part:
            if g not in table_of:
                table_of[g] = len(table_of)
    per_div = []
    for spec in divisions:
        cplace = [0] * 16
        base = [0] * 16
        shift = [0] * 16
        place = [0] * 16
        dtrans = [IDENT] * 16
        gbases = [0, 0, 0]
        for gi, (ttiles, slot_tiles, trans) in enumerate(spec):
            tid = table_of[ttiles]
            gbases[gi] = tid * 1048576
            for sl, t in enumerate(slot_tiles):
                cplace[t] = PLACE[sl] << (20 * gi)
                base[t] = tid * 1048576
                shift[t] = 20 * gi
                place[t] = PLACE[sl]
                dtrans[t] = trans
        per_div.append((cplace, base, shift, place, dtrans, gbases))
    # Per tile, the six divisions' (index step, table base, field
    # shift, digit place); divisions alternate normal / transpose, so
    # a move's digit delta alternates blank-nb / TRANS[blank]-TRANS[nb].
    consts = []
    for tile in range(16):
        row = []
        for cplace, base, shift, place, dtrans, gbases in per_div:
            row.append((cplace[tile], base[tile], shift[tile], place[tile]))
        consts.append(row)
    param = [None] * 4096
    for tile in range(1, 16):
        md = MD[tile]
        (cp0, b0, s0, pl0), (cp1, b1, s1, pl1), (cp2, b2, s2, pl2), \
            (cp3, b3, s3, pl3), (cp4, b4, s4, pl4), (cp5, b5, s5, pl5) = \
            consts[tile]
        for blank in range(16):
            tb = TRANS[blank]
            for nb in NEIGH[blank]:
                dn = blank - nb
                dt = tb - TRANS[nb]
                param[(tile << 8) | (blank << 4) | nb] = (
                    md[blank] - md[nb],
                    dn * cp0, b0, s0, dn * pl0,
                    dt * cp1, b1, s1, dt * pl1,
                    dn * cp2, b2, s2, dn * pl2,
                    dt * cp3, b3, s3, dt * pl3,
                    dn * cp4, b4, s4, dn * pl4,
                    dt * cp5, b5, s5, dt * pl5,
                )
    starts = [(cplace, dtrans, gbases) for cplace, base, shift, place, dtrans, gbases in per_div]
    return tab, param, starts


def solve(board, tab, param, starts):
    """Fewest single-tile slides that solve one board (16 ints)."""
    pos = [0] * 16
    packed = 0
    for i, t in enumerate(board):
        pos[t] = i
        packed |= t << (4 * i)
    blank = pos[0]
    if packed == GOAL:
        return 0
    manh = 0
    for t in range(1, 16):
        manh += MD[t][pos[t]]
    idxs = []
    es = []
    for cplace, dtrans, gbases in starts:
        idx_all = 0
        for t in range(1, 16):
            idx_all += dtrans[t][pos[t]] * cplace[t]
        idxs.append(idx_all)
        es.append(
            tab[gbases[0] + (idx_all & 1048575)]
            + tab[gbases[1] + ((idx_all >> 20) & 1048575)]
            + tab[gbases[2] + ((idx_all >> 40) & 1048575)]
        )
    i0, i1, i2, i3, i4, i5 = idxs
    e0, e1, e2, e3, e4, e5 = es
    h = manh + max(es)
    # Buckets keyed by (f, deepest g first); each bucket is a stack.
    buckets = {}
    keys = []
    key0 = (h << 7) | 127
    buckets[key0] = [(packed, blank, -1, manh,
                      i0, e0, i1, e1, i2, e2, i3, e3, i4, e4, i5, e5)]
    heappush(keys, key0)
    best = {packed: 0}
    best_get = best.get
    buckets_get = buckets.get
    neigh = NEIGH
    goal = GOAL
    while keys:
        key = keys[0]
        stack = buckets[key]
        node = stack.pop()
        if not stack:
            heappop(keys)
        (packed, blank, prev, manh,
         i0, e0, i1, e1, i2, e2, i3, e3, i4, e4, i5, e5) = node
        g = 127 - (key & 127)
        if best_get(packed, 999) < g:
            continue
        ng = g + 1
        bsh = 4 * blank
        for nb in neigh[blank]:
            if nb == prev:
                continue
            tile = (packed >> (4 * nb)) & 15
            npacked = packed ^ (tile << (4 * nb)) ^ (tile << bsh)
            if npacked == goal:
                return ng
            og = best_get(npacked)
            if og is not None and og <= ng:
                continue
            (md, d0, b0, s0, dd0, d1, b1, s1, dd1, d2, b2, s2, dd2,
             d3, b3, s3, dd3, d4, b4, s4, dd4, d5, b5, s5, dd5) = \
                param[(tile << 8) | (blank << 4) | nb]
            nmanh = manh + md
            o0 = (i0 >> s0) & 1048575
            ne0 = e0 - tab[b0 + o0] + tab[b0 + o0 + dd0]
            o1 = (i1 >> s1) & 1048575
            ne1 = e1 - tab[b1 + o1] + tab[b1 + o1 + dd1]
            o2 = (i2 >> s2) & 1048575
            ne2 = e2 - tab[b2 + o2] + tab[b2 + o2 + dd2]
            o3 = (i3 >> s3) & 1048575
            ne3 = e3 - tab[b3 + o3] + tab[b3 + o3 + dd3]
            o4 = (i4 >> s4) & 1048575
            ne4 = e4 - tab[b4 + o4] + tab[b4 + o4 + dd4]
            o5 = (i5 >> s5) & 1048575
            ne5 = e5 - tab[b5 + o5] + tab[b5 + o5 + dd5]
            maxe = ne0
            if ne1 > maxe:
                maxe = ne1
            if ne2 > maxe:
                maxe = ne2
            if ne3 > maxe:
                maxe = ne3
            if ne4 > maxe:
                maxe = ne4
            if ne5 > maxe:
                maxe = ne5
            nf = ng + nmanh + maxe
            best[npacked] = ng
            nkey = (nf << 7) | (127 - ng)
            node2 = (npacked, nb, blank, nmanh,
                     i0 + d0, ne0, i1 + d1, ne1, i2 + d2, ne2,
                     i3 + d3, ne3, i4 + d4, ne4, i5 + d5, ne5)
            st = buckets_get(nkey)
            if st is None:
                buckets[nkey] = [node2]
                heappush(keys, nkey)
            elif st:
                st.append(node2)
            else:
                st.append(node2)
                heappush(keys, nkey)
    return -1


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    data = None
    out_path = None
    if os.path.isdir(in_dir):
        for name in sorted(os.listdir(in_dir)):
            if name.endswith(".in"):
                with open(os.path.join(in_dir, name), "rb") as fh:
                    data = fh.read()
                out_path = os.path.join(out_dir, name[:-3] + ".out")
                break
    if data is None:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    boards = [nums[i:i + 16] for i in range(0, len(nums) - 15, 16)]
    answers = []
    if boards:
        tab, param, starts = build()
        answers = [str(solve(b, tab, param, starts)) for b in boards]
    text = "\n".join(answers)
    if text:
        text += "\n"
    if out_path is not None:
        os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
