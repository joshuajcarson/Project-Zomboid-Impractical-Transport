"""Finds poses no body can take in animation clips: feet turned the wrong way, limbs that bend backwards, wrists folded over, locked arms, joints that snap.
  python scripts/check_poses.py                       the mod's own clips (scripts/check_repo.py runs this, so CI does): exit 1 for a fault that has no issue in KNOWN
  python scripts/check_poses.py <clip or folder> ...  any clips, with every fault
  python scripts/check_poses.py limits <folder>       how far the clips of a folder go: run it on the game's anims_X/Bob to check LIMITS after an update (half a minute)
Plain Python on the parser of tools/blender/zomboid_x.py: no Blender, no game. It knows joints, not looks: a pose that passes can still be ugly, a hand can still miss its
grip or go through the body. Straight knees are no fault, since the game's own characters stand on them."""
import bisect, math, multiprocessing, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLIPS = ROOT / "Contents/mods/ImpracticalTransport/42/media/anims_X/Bob"
sys.path.insert(0, str(ROOT / "tools/blender"))
import zomboid_x as zx

FPS = 30
# Degrees, measured on the 1641 player clips of build 42.23: at most 8 fall outside each, one-frame glitches and tumbles (elbow tick: 15 blows and bites, which also start and end alike).
LIMITS = {
    "foot": (10, 140),      # toes against the shin, 0 = pointed in line with it, 90 = square to it, below 0 = bent back past that
    "foot sideways": 50,    # toes out of the plane the knee bends in
    "wrist": 110,           # hand against forearm, 0 = in line
    "knee": 165, "elbow": 157,      # 0 = straight
    "hinge": 90,            # the axis a knee or elbow bends about, against the one axis the game's bones have there: more than this is backwards
    "locked elbow": 0.6,    # share of the clip
    "elbow tick": 16,       # in a clip that loops: how far an elbow gets from full stretch within two frames, or back to it
    "snap": {"UpperArm": 62, "Forearm": 84, "Hand": 77, "Thigh": 50, "Calf": 68, "Foot": 63},      # turn of a joint from one frame to the next
}
STRAIGHT = 13               # rig.py stops a limb at 99.5 % of its length, 11.5 degrees
BENT = 25                   # from here on the bend of a knee or elbow has a direction worth judging
# Faults that have an issue: (start of the clip's name, fault): issue. Delete the line when the clips are mended; the check asks for it once none of them has the fault.
# shortcut: a line silences its fault in every clip that starts so, also when it gets worse; store the worst angle per clip if these lines stay for long.
KNOWN = {
    **dict.fromkeys([(clip, "knee hinge") for clip in ("Bob_PogoFall", "Bob_PogoGetUp", "Bob_TrikeFall", "Bob_TrikeGetUp", "Bob_StiltsMount", "Bob_StiltsDismount")], 40),
    **dict.fromkeys([(clip, "elbow hinge") for clip in ("Bob_PogoFall", "Bob_TrikeFall", "Bob_UniFall")], 40),
    **dict.fromkeys([(clip, f"{bone} snap") for clip in ("Bob_StiltsMount", "Bob_StiltsDismount", "Bob_TrikeFall") for bone in ("Thigh", "Calf", "Foot")], 40),
    **dict.fromkeys([("Bob_StiltsOver", fault) for fault in ("knee", "knee hinge", "foot", "foot sideways", "Thigh snap", "Calf snap", "Foot snap")], 41),
    **dict.fromkeys([(f"Bob_Stilts{clip}", "wrist") for clip in ("Walk", "Idle", "Turn", "Over", "Mount", "Dismount")], 43),
    ("Bob_StiltsMount", "Forearm snap"): 44,
    **dict.fromkeys([(f"Bob_Pogo{clip}", "wrist") for clip in ("Mount", "Dismount", "GetUp")], 45),
    **dict.fromkeys([(f"Bob_Trike{clip}", "foot") for clip in ("Ride", "Idle", "Slip", "Turn", "Mount", "Dismount")], 46),
    **dict.fromkeys([(f"Bob_Trike{clip}", "locked elbow") for clip in ("Ride", "Idle", "Slip", "Turn", "Pushed")], 46),
    **dict.fromkeys([("Bob_TrikeFall", "foot"), ("Bob_TrikeFall", "locked elbow"), ("Bob_PogoFall", "foot")], 47),
    **dict.fromkeys([("Bob_UniSlip", "elbow tick"), ("Bob_UniSlip", "wrist")], 48),
    **dict.fromkeys([("Bob_SkateGlideS", "elbow tick"), ("Bob_SkateGlideRunS", "elbow tick")], 49),
    ("Bob_UniGetUp", "foot"): 50,
}


def dot(a, b): return sum(i * j for i, j in zip(a, b))
def add(a, b): return tuple(i + j for i, j in zip(a, b))
def sub(a, b): return tuple(i - j for i, j in zip(a, b))
def scaled(a, s): return tuple(i * s for i in a)
def unit(a): return scaled(a, 1 / (math.sqrt(dot(a, a)) or 1))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def across(a, along): return sub(a, scaled(along, dot(a, along)))      # the part of a square to the unit vector `along`
def angle(a, b): return math.degrees(math.acos(max(-1, min(1, dot(unit(a), unit(b))))))
def times(a, b): return (a[0] * b[0] - dot(a[1:], b[1:]), *add(add(scaled(b[1:], a[0]), scaled(a[1:], b[0])), cross(a[1:], b[1:])))      # quaternions, w first
def back(q): return (q[0], -q[1], -q[2], -q[3])
def turned(q, v): return times(times(q, (0, *v)), back(q))[1:]
def turn_between(a, b): return math.degrees(2 * math.acos(min(1, abs(dot(a, b)))))


def key_at(ticks, values, tick):
    i = bisect.bisect_right(ticks, tick)
    if i in (0, len(ticks)): return values[max(0, i - 1)]
    w = (tick - ticks[i - 1]) / (ticks[i] - ticks[i - 1]); a, b = values[i - 1], values[i]
    if len(a) == 4 and dot(a, b) < 0: b = scaled(b, -1)
    return add(a, scaled(sub(b, a), w))


def read(path):
    """The clip's frames as `placed` gives them: the pelvis, the limbs and what they hang off."""
    root = zx.parse_x(path); parent = {}
    def walk(block, above):
        parent[block.name] = above
        for child in block.find("Frame"): walk(child, block.name)
    for block in root.find("Frame"): walk(block, None)
    per_second = next(b.nums[0] for b in root.kids if b.kind == "AnimTicksPerSecond" and b.nums)
    tracks = {}
    for animation in root.find("AnimationSet")[0].find("Animation"):
        for key in animation.find("AnimationKey"):
            kind, count = int(key.nums[0]), int(key.nums[1])
            if kind not in (0, 2) or not count: continue
            size = 2 + int(key.nums[3]); rows = [key.nums[2 + i * size:2 + (i + 1) * size] for i in range(count)]
            tracks[animation.find("ref")[0].strs[0], kind] = [r[0] for r in rows], [unit(back(r[2:])) if kind == 0 else tuple(r[2:]) for r in rows]      # rotation keys are conjugated
    order = []
    def need(bone):
        if bone and bone not in order: need(parent[bone]); order.append(bone)
    for side in "LR":
        for bone in ("Finger1", "Toe0"): need(f"Bip01_{side}_{bone}")
    last = max(ticks[-1] for ticks, _ in tracks.values())
    return [placed({bone: (parent[bone], unit(key_at(*tracks[bone, 0], f / FPS * per_second)), key_at(*tracks[bone, 2], f / FPS * per_second)) for bone in order}) for f in range(round(last / per_second * FPS) + 1)]


def placed(local):
    """{bone: (parent, local rotation, local position, world rotation, world position)} from the first three of those; parents come before children."""
    pose = {}
    for bone, (parent, rotation, position, *_) in local.items():
        turn, origin = pose[parent][3:] if parent else ((1, 0, 0, 0), (0, 0, 0))
        pose[bone] = parent, rotation, position, unit(times(turn, rotation)), add(origin, turned(turn, position))
    return pose


def joints(pose, side):
    """Every angle of one side of the body in one frame."""
    rotation = lambda bone: pose[f"Bip01_{side}_{bone}"][3]
    def along(bone, child): return unit(sub(pose[f"Bip01_{side}_{child}"][4], pose[f"Bip01_{side}_{bone}"][4]))
    thigh, shin, foot = along("Thigh", "Calf"), along("Calf", "Foot"), along("Foot", "Toe0")
    upper, fore, hand = along("UpperArm", "Forearm"), along("Forearm", "Hand"), along("Hand", "Finger1")
    out = {"knee": angle(thigh, shin), "elbow": angle(upper, fore), "wrist": angle(fore, hand)}
    for joint, bone, a, b in (("knee", "Thigh", thigh, shin), ("elbow", "UpperArm", upper, fore)):
        out[f"{joint} hinge"] = angle(turned(back(rotation(bone)), cross(a, b)), (0, 1, 0)) if out[joint] > BENT else 0      # +y in every clip of the game
    # The front of the shin: where the knee points, or with a straight leg the pelvis's front, swung along with the leg.
    if out["knee"] > BENT: front = thigh
    else:
        pelvis = pose["Bip01_Pelvis"][3]; front, down = turned(pelvis, (0, 0, 1)), turned(pelvis, (-1, 0, 0)); axis = cross(down, shin); lean = 1 + dot(down, shin)
        if lean > 0.01: front = add(add(front, cross(axis, front)), scaled(cross(axis, cross(axis, front)), 1 / lean))
    front = unit(across(front, shin))
    out["foot"] = math.degrees(math.atan2(dot(foot, front), dot(foot, shin))); out["foot sideways"] = math.degrees(math.asin(max(-1, min(1, dot(foot, cross(shin, front))))))
    return out


def measure(frames):
    """{measure: [(value, frame, side), ...]} over the whole clip."""
    found = {}
    note = lambda name, value, frame, side: found.setdefault(name, []).append((value, frame, side))
    for side in "LR":
        angles = [joints(pose, side) for pose in frames]
        for f, a in enumerate(angles):
            for name, value in a.items(): note(name, value, f, side)
        elbow = [a["elbow"] for a in angles]; note("locked elbow", sum(e < STRAIGHT for e in elbow) / len(elbow), 0, side)
        turns = lambda bone, a, b: turn_between(frames[a][f"Bip01_{side}_{bone}"][1], frames[b][f"Bip01_{side}_{bone}"][1])
        for bone in LIMITS["snap"]:
            for f in range(1, len(frames)): note(f"{bone} snap", turns(bone, f - 1, f), f, side)
        if len(frames) > 3 and max(turns(bone, 0, -1) for bone in LIMITS["snap"]) < 3:      # it loops
            n = len(frames) - 1
            for f in range(n):
                if elbow[f] < STRAIGHT: note("elbow tick", max(abs(elbow[(f + step) % n] - elbow[f]) for step in (-2, 2)), f, side)
    return found


def outside(name, value):
    if name == "foot": return not LIMITS["foot"][0] <= value <= LIMITS["foot"][1]
    if name.endswith("hinge"): return value > LIMITS["hinge"]
    if name.endswith("snap"): return value > LIMITS["snap"][name.split()[0]]
    return abs(value) > LIMITS[name]


def faults(frames):
    """{measure: what is wrong, in words}"""
    out = {}
    for name, values in measure(frames).items():
        bad = [v for v in values if outside(name, v[0])]
        if not bad: continue
        worst = max(bad, key=lambda v: abs(v[0] - 75) if name == "foot" else abs(v[0]))      # 75: the middle of the foot's range
        if name == "locked elbow": out[name] = " and ".join(f"{side} {value:.0%} of the clip" for value, _, side in bad); continue
        where = "; ".join(f"{side} frames {spans(sorted(f for _, f, s in bad if s == side))}" for side in "LR" if any(s == side for *_, s in bad))
        out[name] = f"{worst[0]:.0f} degrees at frame {worst[1]} {worst[2]} ({where})"
    return out


def spans(frames):
    runs = []
    for f in frames:
        if runs and f == runs[-1][1] + 1: runs[-1][1] = f
        else: runs.append([f, f])
    return ", ".join(f"{a}-{b}" if b > a else f"{a}" for a, b in runs)


def repo_problems():
    selftest(); problems, seen = [], set()
    for path in sorted(CLIPS.glob("*.X")):
        try: found = faults(read(path))
        except Exception as e: problems.append(f"{path.name}: cannot be read as a clip: {e!r}"); continue
        for name, text in found.items():
            known = {key for key in KNOWN if path.stem.startswith(key[0]) and key[1] == name}
            if known: seen |= known
            else: problems.append(f"{path.name}: {name}: {text} (scripts/check_poses.py)")
    return problems + [f"scripts/check_poses.py: {clip} no longer has the fault '{name}' (issue {KNOWN[clip, name]}): delete its line in KNOWN" for clip, name in KNOWN.keys() - seen]


def clips_in(names):
    return [f for name in map(pathlib.Path, names) for f in (sorted(p for p in name.iterdir() if p.suffix.lower() == ".x") if name.is_dir() else [name])]


def selftest():
    """A clip that is right, then the same clip with one thing wrong at a time."""
    good = read(CLIPS / "Bob_SkateIdle.X"); middle = len(good) // 2
    def with_turn(bone, axis, degrees, when=lambda f: True, instead=False):
        half = math.radians(degrees) / 2; extra = (math.cos(half), *scaled(axis, math.sin(half)))
        def wrong(pose): parent, rotation, position = pose[bone][:3]; return placed(pose | {bone: (parent, extra if instead else times(extra, rotation), position)})
        return set(faults([wrong(pose) if when(f) else pose for f, pose in enumerate(good)]))
    hinge = (0, 1, 0)
    assert faults(good) == {}, f"the self-test needs Bob_SkateIdle.X without faults: {faults(good)}"
    assert "foot" in with_turn("Bip01_L_Foot", hinge, 70) and "foot" in with_turn("Bip01_L_Foot", hinge, -70)      # one past each end
    assert "foot sideways" in with_turn("Bip01_R_Foot", (1, 0, 0), 90)
    assert "wrist" in with_turn("Bip01_R_Hand", hinge, 130)
    assert "knee" in with_turn("Bip01_L_Calf", hinge, 172, instead=True) and "elbow" in with_turn("Bip01_L_Forearm", hinge, 172, instead=True)
    assert with_turn("Bip01_L_Calf", hinge, -60, instead=True) >= {"knee hinge"} and with_turn("Bip01_R_Forearm", hinge, -60, instead=True) >= {"elbow hinge"}
    assert with_turn("Bip01_L_Forearm", hinge, 5, instead=True) == {"locked elbow"}
    assert with_turn("Bip01_L_Forearm", hinge, 5, lambda f: abs(f - middle) < 5, instead=True) >= {"elbow tick"}
    assert "UpperArm snap" in with_turn("Bip01_R_UpperArm", (1, 0, 0), 80, lambda f: f == middle)


def extremes(path): return path.stem, {name: (min(values)[0], max(values)[0]) for name, values in measure(read(path)).items()}


def show_limits(folder):
    with multiprocessing.Pool() as pool: clips = pool.map(extremes, clips_in([folder]), chunksize=16)
    for name in sorted({name for _, found in clips for name in found}):
        rows = sorted((found[name][1], clip) for clip, found in clips if name in found); share = lambda p: rows[min(len(rows) - 1, int(p * len(rows)))][0]
        over = [clip for clip, found in clips if name in found and any(outside(name, v) for v in found[name])]
        print(f"{name}: lowest {min(found[name][0] for _, found in clips if name in found):.1f}; highest of a clip: half {share(.5):.1f}, 99% {share(.99):.1f}, 99.8% {share(.998):.1f}, all {rows[-1][0]:.1f}; outside in {len(over)} of {len(rows)}: {', '.join(over[:8])}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["limits", folder]: show_limits(folder); sys.exit()
        case []: problems = repo_problems()
        case names: problems = [f"{path.name}: {name}: {text}" for path in clips_in(names) for name, text in faults(read(path)).items()]
    print("\n".join(problems) if problems else "poses ok")
    sys.exit(1 if problems else 0)
