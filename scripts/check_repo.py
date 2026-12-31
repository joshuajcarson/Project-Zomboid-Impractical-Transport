"""Repo checks that need no game (run by CI and before every push):
  python scripts/check_repo.py
XML well-formed, Lua compiles (Lua 5.1 through lupa), .X files have the DirectX header, every anim node names a clip that exists, the anim nodes are what their generator writes, no conflict markers, the mod's items point at textures that exist, and no clip has a pose a body cannot take (check_poses.py). Where the game is installed
(so not on CI) also that it still has every clip and loot list we use by name: a Zomboid update that renames one breaks us without an error. Exit 0 = pass."""
import ast, pathlib, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
import check_assets, check_poses

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEDIA = ROOT / "Contents/mods/ImpracticalTransport/42/media"
problems = []
def bad(msg): problems.append(msg)

for f in list(MEDIA.rglob("*.xml")):
    try: ET.parse(f)
    except ET.ParseError as e: bad(f"{f.relative_to(ROOT)}: not well-formed XML ({e})")

# Lua syntax: lupa embeds a real Lua 5.1 (the game's Kahlua is 5.1 too): pip install -r requirements-dev.txt. Compile only, nothing is run.
try:
    from lupa import lua51
    compile_lua = lua51.LuaRuntime().eval("loadstring")
except ImportError:
    compile_lua = None
    problems.append("lupa is not installed (pip install -r requirements-dev.txt): the Lua syntax check cannot run")
if compile_lua:
    names = re.findall(r"^commands\.(\w+) =", (ROOT / "scripts/smoke_bot.lua").read_text(encoding="utf-8"), re.M)
    for name in {n for n in names if names.count(n) > 1}: bad(f"scripts/smoke_bot.lua: two commands are called {name}, the later one replaces the other")
    for f in [*MEDIA.rglob("*.lua"), ROOT / "scripts/smoke_bot.lua"]:
        result = compile_lua(f.read_text(encoding="utf-8"))      # a function when it compiles; (nil, message) when it does not
        isinstance(result, tuple) and bad(f"{f.relative_to(ROOT)}: Lua syntax: {result[1]}")

for f in [*ROOT.glob("scripts/*.py"), *ROOT.glob("tools/**/*.py")]:
    try: ast.parse(f.read_text(encoding="utf-8"))
    except SyntaxError as e: bad(f"{f.relative_to(ROOT)}: Python syntax error line {e.lineno}")

VANILLA_CLIPS = {"Bob_FallLanding_HeavyFall", "Bob_GetUp_Front", "Bob_IdleReadBook", "Bob_IdleEating1Hand", "Bob_DrinkFromBottle", "Bob_Idle", "Bob_IdleLooting_Mid", "Bob_IdleLooting_High"} | set(re.findall(r'\("(Bob_\w+)"', re.search(r"^EMOTES = .*?\}$", (ROOT / "tools/make_gait_nodes.py").read_text(encoding="utf-8"), re.M | re.S)[0]))      # the game's own, referenced by name only
clips = {f.stem for f in (MEDIA / "anims_X").rglob("*.X")} | VANILLA_CLIPS
for f in (MEDIA / "anims_X").rglob("*.X"):
    f.read_text(encoding="latin-1").startswith("xof 0303txt") or bad(f"{f.relative_to(ROOT)}: not a text DirectX file")
for f in (MEDIA / "AnimSets").rglob("*.xml"):
    if f.name.startswith("coast_") and "<m_Looped>false</m_Looped>" not in f.read_text(encoding="utf-8"): bad(f"{f.relative_to(ROOT)}: a glide that loops ends in a second shove")
    m = re.search(r"<m_AnimName>([^<]+)</m_AnimName>", f.read_text(encoding="utf-8"))
    if m and m.group(1) not in clips: bad(f"{f.relative_to(ROOT)}: clip {m.group(1)} is not in anims_X/Bob")

with tempfile.TemporaryDirectory() as folder:
    subprocess.run([sys.executable, str(ROOT / "tools/make_gait_nodes.py"), folder], stdout=subprocess.DEVNULL, check=True)
    nodes = lambda root: {f.relative_to(root).as_posix(): f.read_text(encoding="utf-8") for f in root.rglob("*.xml")}
    ours, made = nodes(MEDIA / "AnimSets"), nodes(pathlib.Path(folder))
    del ours["player/bumped/fall_stilts.xml"]      # made by hand
    for name in sorted(ours.keys() | made.keys()):
        ours.get(name) == made.get(name) or bad(f"AnimSets/{name} is not what tools/make_gait_nodes.py writes: " + ("delete it" if name not in made else "run it"))

for f in (ROOT / name for name in subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()):
    if f.is_file() and f.suffix in {".py", ".lua", ".txt", ".md", ".xml"}:
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if line.startswith(("<<<<<<< ", ">>>>>>> ")): bad(f"{f.relative_to(ROOT)}:{i}: merge conflict marker")
for f in (MEDIA / "scripts").glob("*.txt"):
    for icon in re.findall(r"^\s*Icon\s*=\s*(\w+)", f.read_text(encoding="utf-8"), re.M):
        (MEDIA / "textures" / f"Item_{icon}.png").exists() or bad(f"{f.name}: Icon {icon} has no textures/Item_{icon}.png")

for name, body in re.findall(r"^\s*item\s+(\w+)\s*\{(.*?)\}", (MEDIA / "scripts/ImpracticalTransport_items.txt").read_text(encoding="utf-8"), re.M | re.S):
    "DisplayCategory" in body or bad(f"item {name} has no DisplayCategory: the inventory calls a held ride a weapon")
    "WorldStaticModel" in body or bad(f"item {name} has no WorldStaticModel: it cannot be placed on the ground")
    "BodyLocation" not in body or "CanHaveHoles = false" in body or bad(f"item {name} is worn and lacks CanHaveHoles = false: it tears, and a torn one cannot be put on")

# Looks: every colour of a ride has its model or texture choice, its texture and its icon, in the same order everywhere.
models = dict(re.findall(r"^    model (\w+)\s*\{(.*?)^    \}", (MEDIA / "scripts/ImpracticalTransport_models.txt").read_text(encoding="utf-8"), re.M | re.S))
looks = re.findall(r'"(\w*)"', re.search(r"local LOOKS = \{(.*?)\}", (MEDIA / "lua/shared/ImpracticalTransportLooks.lua").read_text(encoding="utf-8"))[1])
for ride, worn in (("PogoStick", False), ("Tricycle", False), ("Unicycle", False), ("RollerSkates", True), ("Stilts", True)):
    if worn:
        choices = re.findall(r"<textureChoices>ImpracticalTransport\\(\w+)<", (MEDIA / f"clothing/clothingItems/{ride}.xml").read_text(encoding="utf-8"))
        icons = re.search(rf"IconsForTexture = ({ride}[\w;]*)", (MEDIA / "scripts/ImpracticalTransport_items.txt").read_text(encoding="utf-8"))
        choices == [f"{ride}{l}_texture" for l in looks] and icons and icons[1].split(";") == [ride + l for l in looks] or bad(f"{ride}: textureChoices and IconsForTexture do not list the looks {looks} in the same order")
        "texture" in models[f"{ride}_Ground"] and bad(f"model {ride}_Ground names a texture: on the ground every pair would have that one look")
    for look in looks:
        place = lambda model: re.findall(r"^\s*((?:mesh|scale|rotate|offset) = .*)", models.get(model, ""), re.M)
        worn or place(f"{ride}_3d{look}") == place(f"{ride}_3d") or bad(f"model {ride}_3d{look} has another mesh, scale, rotate or offset than {ride}_3d: it would sit differently in the hands")
        if not worn: f"{ride}{look}_texture" in models.get(f"{ride}_3d{look}", "") or bad(f"no model {ride}_3d{look} with the texture {ride}{look}_texture")
        for f in (f"Item_{ride}{look}.png", f"ImpracticalTransport/{ride}{look}_texture.png"): (MEDIA / "textures" / f).exists() or bad(f"textures/{f} is missing: run tools/blender/colours.py")

# Loot: every list the loot file uses is in our verified names file, every item is one of ours.
loot = (MEDIA / "lua/server/ImpracticalTransportLoot.lua").read_text(encoding="utf-8")
known_lists = {l.strip() for l in (ROOT / "scripts/loot_list_names.txt").read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
our_items = set(re.findall(r"^\s*item\s+(\w+)", (MEDIA / "scripts/ImpracticalTransport_items.txt").read_text(encoding="utf-8"), re.M))
our_lists = re.findall(r"^    (\w+) = \{(.*)\},?\s*$", loot, re.M)
for lst, body in our_lists:
    lst in known_lists or bad(f"ImpracticalTransportLoot.lua: list {lst} is not in scripts/loot_list_names.txt")
    for item in re.findall(r"(\w+) = [\d.]+", body): item in our_items or bad(f"ImpracticalTransportLoot.lua: item {item} is not in ImpracticalTransport_items.txt")

# The same names, looked up in the game itself.
if check_assets.GAME.is_dir():
    media = check_assets.GAME / "media"
    game_clips = {f.stem.lower() for f in (media / "anims_X").rglob("*")}
    game_lists = set(re.findall(r"^\t(\w+)\s*=\s*\{", (media / "lua/server/Items/ProceduralDistributions.lua").read_text(encoding="utf-8", errors="ignore"), re.M))
    for clip in sorted(VANILLA_CLIPS): clip.lower() in game_clips or bad(f"the installed game has no clip {clip}, which our anim nodes play")
    for lst, _ in our_lists: lst in game_lists or bad(f"the installed game has no loot list {lst}, which ImpracticalTransportLoot.lua fills")
    # Where a zombie on stilts plays our clip over the game's (rank 0, see make_gait_nodes.py), both need the same number of conditions: with fewer ours is not seen, with more the game's events are lost.
    def conditions(node):
        """How many it has, with those of the node it extends."""
        root = ET.parse(node).getroot(); base = root.get("x_extends")
        names = conditions(node.parent / (base if base.lower().endswith(".xml") else base + ".xml")) if base else set()
        return names | {c.get("x_name") or f"{node.stem}{i}" for i, c in enumerate(root.findall("m_Conditions"))}
    LEFT = {"Default": "no condition: ours plays alone, once", "ShotBellyStepFromBehind": "stilts_hit_belly and stilts_hit_belly_behind are ranked above it",
            "EatingBodyFromBehind_RAG": "a meal is on the ground, without StiltsZombie"}
    for state in sorted({f.parent for f in (MEDIA / "AnimSets/zombie").rglob("*.xml") if "<m_ConditionPriority>0<" in f.read_text(encoding="utf-8")}):
        ours = {len(conditions(f)) for f in state.glob("*.xml") if "<m_ConditionPriority>0<" in f.read_text(encoding="utf-8")}
        theirs = list((media / "AnimSets/zombie" / state.name).rglob("*.xml")) or bad(f"the installed game has no zombie state {state.name}") or []
        for node in theirs:
            if node.stem not in LEFT and "agdoll" not in node.stem and len(conditions(node)) not in ours: bad(f"zombie/{state.name}: the game's {node.stem} has {len(conditions(node))} conditions, ours {sorted(ours)}: a zombie on stilts sinks or hangs there")
    # Where it falls ours plays instead of the game's, with a copy of its events.
    def merged(node):
        """Its clip, and its conditions and events by x_name, over those of the node it extends (a child may give only the fields it changes)."""
        root = ET.parse(node).getroot(); base = root.get("x_extends")
        clip, parts = merged(node.parent / (base if base.lower().endswith(".xml") else base + ".xml")) if base else (None, {})
        for i, e in enumerate((*root.findall("m_Conditions"), *root.findall("m_Events"))): key = e.get("x_name") or f"{node.stem}{i}"; parts[key] = parts.get(key, {}) | {f.tag: f.text or "" for f in e}
        return root.findtext("m_AnimName") or clip, parts
    def falls(node):
        """Its clip, the FromBehind it asks for, its (event, value) pairs."""
        clip, parts = merged(node); parts = parts.values()
        return clip, next((c["m_Value"] for c in parts if c.get("m_Name") == "FromBehind"), None), {(e["m_EventName"].lower(), e.get("m_ParameterValue", "")) for e in parts if "m_EventName" in e}
    DOWN = {"falldown-eatingbody", "falldown-whilesitting", "falldown-onknees"}      # on the ground already
    for state in sorted((media / "AnimSets/zombie").iterdir()):
        if "ragdoll" in state.name or state.name in DOWN or not re.match(r"falldown|knockeddown|staggerback-knockeddown|hitreaction-shothead|.*-falldown$", state.name): continue
        ours = [falls(f) for f in (MEDIA / "AnimSets/zombie" / state.name).glob("stilts_fall_*.xml")]
        for node in state.rglob("*.xml"):
            clip, behind, events = falls(node)
            if clip and not any(b in (None, behind) and e == events for _, b, e in ours): bad(f"zombie/{state.name}: no stilts_fall node with the events of the game's {node.stem}: {sorted(events)}")
else: print(f"no game at {check_assets.GAME} (set PZ_DIR): not compared with the game's files")

problems += check_assets.repo_problems() + check_poses.repo_problems()

print("\n".join(problems) if problems else "repo checks ok")
sys.exit(1 if problems else 0)
