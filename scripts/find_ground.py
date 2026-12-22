"""Find real map squares of a ground class, straight from the game's map files (read only, no game needed).
  python scripts/find_ground.py <class> [cells]     class: a SURFACES pattern of ImpracticalTransport.lua (sand, dirt, road_, water, ...), "none" for unclassified
Prints the longest straight west-east strips of that ground (at least STRIP squares, outdoors, nothing but floor on them), one per map cell, best first. Put a good one in
scripts/test_places.json and go there with `scripts/live.py go`. `cells` limits how many map cells are read (default 25, those with the most matching sprites named first).
The class of a tile comes from the same tables as scripts/terrain_classes.py, so it agrees with what the mod decides in game."""
import struct, sys
from find_rooms import CELL, MAP, cell_corner, read_header
from terrain_classes import classify, floor_tiles
CHUNK, STRIP = 8, 8      # squares per side of a chunk, shortest strip worth a walk


def ground_level(pack, lowest):
    """{(x, y): [tile numbers]} of level 0 for the outdoor squares of a cell. A chunk is a run of squares ordered level, x, y; a count of -1 skips squares, else it is
    1 + the number of tiles, and the room number comes before the tiles."""
    d = pack.read_bytes()
    assert d[:4] == b"LOTP", pack
    chunks = struct.unpack_from("<i", d, 8)[0]; side = CELL // CHUNK
    squares = {}
    for c in range(chunks):
        p = struct.unpack_from("<q", d, 12 + 8 * c)[0]
        skip = 0
        for i in range((1 - lowest) * CHUNK * CHUNK):
            if skip: skip -= 1; continue
            count = struct.unpack_from("<i", d, p)[0]; p += 4
            if count == -1: skip = struct.unpack_from("<i", d, p)[0] - 1; p += 4; continue
            if count < 2: continue
            room = struct.unpack_from("<i", d, p)[0]
            tiles = struct.unpack_from(f"<{count - 1}i", d, p + 4); p += 4 * count
            level, rest = divmod(i, CHUNK * CHUNK)
            if level + lowest == 0 and room == -1: squares[(c // side) * CHUNK + rest // CHUNK, (c % side) * CHUNK + rest % CHUNK] = tiles
    return squares


def strips(want, cells):
    material = floor_tiles()
    is_want = lambda name: name in material and (classify(f"{material[name]} {name}".lower()) or "none") == want
    named = []
    for header in MAP.glob("*.lotheader"):
        names, lowest, _ = read_header(header); hits = {i for i, n in enumerate(names) if is_want(n)}
        if hits: named.append((len(hits), header, lowest, hits))
    for _, header, lowest, hits in sorted(named, key=lambda t: (-t[0], t[1].name))[:cells]:
        cx, cy = cell_corner(header)
        squares = ground_level(MAP / f"world_{header.stem}.lotpack", lowest)
        good = {at for at, tiles in squares.items() if len(tiles) == 1 and tiles[0] in hits}
        best = (0, 0, 0)
        for y in range(CELL):
            run = 0
            for x in range(CELL):
                run = run + 1 if (x, y) in good else 0
                best = max(best, (run, x - run + 1, y))
        if best[0] >= STRIP: yield best[0], cx + best[1], cy + best[2], len(good)


if __name__ == "__main__":
    want, cells = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 25
    found = sorted(strips(want, cells), reverse=True)[:12]
    for length, x, y, total in found: print(f"{want}: {length} squares east from x={x} y={y}  ({total} bare squares of it in the cell)")
    found or sys.exit(f"no strip of {want} found")
