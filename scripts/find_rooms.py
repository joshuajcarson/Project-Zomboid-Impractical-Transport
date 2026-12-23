"""List rooms by name substring from the game's map files (read only): python scripts/find_rooms.py <substring> ...      e.g. toy sport"""
import re, struct, sys
from check_assets import GAME

MAP = GAME / "media/maps/Muldraugh, KY"; assert MAP.is_dir(), f"no game map at {MAP} (set PZ_DIR)"
CELL = 256      # squares per side of a map cell, one .lotheader and one .lotpack each


def cell_corner(path): return [CELL * int(n) for n in re.findall(r"\d+", path.stem)]


def read_header(path):
    """(sprite names in the order the .lotpack numbers them, lowest level, [(room name, level, [(x, y, w, h)])]) of a cell."""
    d = path.read_bytes(); assert d[:4] == b"LOTH", path
    def line(p): e = d.index(b"\n", p); return d[p:e].decode().strip(), e + 1
    p, sprites, rooms = 12, [], []
    for _ in range(struct.unpack_from("<i", d, 8)[0]): name, p = line(p); sprites.append(name)
    lowest = struct.unpack_from("<i", d, p + 8)[0]      # after the chunk's width and height; negative with basements
    count = struct.unpack_from("<i", d, p + 16)[0]; p += 20
    for _ in range(count):
        name, p = line(p); level, n = struct.unpack_from("<ii", d, p); p += 8
        rooms.append((name, level, [struct.unpack_from("<iiii", d, p + 16 * i) for i in range(n)])); p += 16 * n
        p += 4 + 12 * struct.unpack_from("<i", d, p)[0]      # the room's objects
    return sprites, lowest, rooms


if __name__ == "__main__":
    wanted = sys.argv[1:] or sys.exit(__doc__)
    for f in sorted(MAP.glob("*.lotheader")):
        cx, cy = cell_corner(f)
        for name, level, rects in read_header(f)[2]:
            x, y, w, h = rects[0]
            if any(s in name.lower() for s in wanted): print(f"{name:24} z{level} x={cx + x} y={cy + y} {w}x{h} ({len(rects)} rects) {f.name}")
