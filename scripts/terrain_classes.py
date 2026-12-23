"""Which floor sprite families the mod's ground classes (SURFACES in ImpracticalTransport.lua) cover, derived from the game's tile definitions (read only).
  python scripts/terrain_classes.py
The match mirrors groundAt: label = FloorMaterial + " " + sprite name, lower case; the first SURFACES pattern found at a word start wins."""
import collections, pathlib, re
from check_assets import GAME
HERE = pathlib.Path(__file__).resolve().parent.parent
LUA = HERE / "Contents/mods/ImpracticalTransport/42/media/lua/client/ImpracticalTransport.lua"
TILES = GAME / "media/tile_definitions/newtiledefinitions.tiles.txt"
# families a rider can stand on (the ground under the feet, not walls, roofs or furniture): anything with "floor" in its name plus the outdoor ground sets
FLOOR_FAMILY = re.compile(r"floor|^blends_natural|^blends_street_|^e_exterior_snow|^e_newgrassbase_snow|^industry_railroad")

surfaces = [(m.group(1), float(m.group(2)), float(m.group(3)), "paved" in m.group(0))
            for m in re.finditer(r'\{ "([^"]+)",\s*speed = ([\d.]+), stumble = ([\d.]+)[^}]*\}', LUA.read_text(encoding="utf-8"))]
assert surfaces, "no SURFACES found in the Lua"

def classify(label):
    for pat, speed, stumble, paved in surfaces:
        if re.search(r"(?<![a-z])" + re.escape(pat), label): return pat
    return None

def floor_tiles():
    """{sprite name: FloorMaterial or ""} of every tile a rider can stand on."""
    tiles, name, props = {}, None, None
    for line in TILES.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        m = re.match(r"// (\S+)$", s)
        if m and props is None: name = m.group(1)
        elif s == "tile": props = {}
        elif props is not None and s == "}":
            if FLOOR_FAMILY.search(re.sub(r"_\d+$", "", name)) and ("solidfloor" in props or "FloorMaterial" in props): tiles[name] = props.get("FloorMaterial", "")
            props = None
        elif props is not None and "=" in s:
            k, v = [x.strip() for x in s.split("=", 1)]; props[k] = v
    return tiles

def main():
    families = {pat: collections.Counter() for pat, *_ in surfaces}; families[None] = collections.Counter()
    for name, material in floor_tiles().items(): families[classify(f"{material} {name}".lower())][re.sub(r"_\d+$", "", name)] += 1
    for pat, speed, stumble, _ in surfaces: print(f"{pat:14} speed {speed:.2f} stumble {stumble:.1f}  families: {', '.join(sorted(families[pat])) or '(none in the tile definitions)'}")
    print("unclassified:", ", ".join(f"{family} ({n})" for family, n in sorted(families[None].items())))

if __name__ == "__main__": main()
