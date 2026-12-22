"""Writes every anim node of the transports into media/AnimSets/player (all but the hand-made bumped/fall_stilts.xml). The clips come from tools/blender/.
  python tools/make_gait_nodes.py
A folder is a state of the engine: idle, movement (walking), run, sprint. A node plays when its conditions hold and beats nodes of a lower priority. The conditions
are variables that ImpracticalTransport.lua sets: <Name>Active, <Name>Tier ("0" full pace, "1" and "2" slower, "3" fast), <Name>Stall (a slip),
<Name>Transition ("mount", "dismount"), SkatesCoast and SkatesCoastGait."""
import pathlib
PLAYER = pathlib.Path(__file__).resolve().parents[1] / "Contents/mods/ImpracticalTransport/42/media/AnimSets/player"
STATES = {"movement": "", "run": "Run", "sprint": "Run"}      # moving states -> clip suffix of the gait
TIERS = ("", "T1", "T2")                                      # clip suffix of each <Name>Tier
TRANSPORTS = {
    "Pogo": dict(ride="Bob_PogoHop", idle="Bob_PogoIdle", states=STATES | {"sprint": "Sprint"}, sound=("ImpracticalTransportPogoBounce", 0.83), held=True),      # sound: played at that share of the clip, the touchdown
    "Trike": dict(ride="Bob_TrikeRide", idle="Bob_TrikeIdle", held=True, slip=True),
    "Uni": dict(ride="Bob_UniRide", idle="Bob_UniIdle", held=True, slip=True),
    "Skates": dict(ride="Bob_SkateGlide", idle="Bob_SkateIdle", tiers=TIERS + ("F",), coast="Bob_SkateCoast"),
    "Stilts": dict(ride="Bob_StiltsWalk", idle="Bob_StiltsIdle"),
}


def write(folder, name, clip, conditions, priority, blend, once=False, sound=None):
    lines = [f"<m_Name>{name}</m_Name>", f"<m_AnimName>{clip}</m_AnimName>", f"<m_Priority>{priority}</m_Priority>", f"<m_ConditionPriority>{priority}</m_ConditionPriority>"]
    lines += ["<m_Looped>false</m_Looped>"] if once else ["<m_deferredBoneAxis>Y</m_deferredBoneAxis>", "<m_SyncTrackingEnabled>false</m_SyncTrackingEnabled>"]      # Y: the axis along which the clip carries the rider
    lines.append(f"<m_BlendTime>{blend:.2f}</m_BlendTime>")
    for variable, value in conditions.items():
        kind, tag, text = ("BOOL", "m_Value", str(value).lower()) if isinstance(value, bool) else ("STRING", "m_StringValue", value)
        lines += ["<m_Conditions>", f"\t<m_Name>{variable}</m_Name>", f"\t<m_Type>{kind}</m_Type>", f"\t<{tag}>{text}</{tag}>", "</m_Conditions>"]
    if sound: lines += ["<m_Events>", "\t<m_EventName>PlaySound</m_EventName>", f"\t<m_TimePc>{sound[1]}</m_TimePc>", f"\t<m_ParameterValue>{sound[0]}</m_ParameterValue>", "</m_Events>"]
    text = '<?xml version="1.0" encoding="utf-8"?>\n<animNode>\n' + "".join(f"\t{line}\n" for line in lines) + "</animNode>\n"
    (PLAYER / folder / f"{name}.xml").write_text(text, encoding="utf-8", newline="\n"); print("wrote", folder, name)


for name, t in TRANSPORTS.items():
    low, active = name.lower(), {f"{name}Active": True}
    tiers = list(enumerate(t.get("tiers", TIERS)))
    numbered = lambda stem, level: stem if level == 0 else f"{stem}_t{level}"
    write("idle", f"idle_{low}", t["idle"], active | {"isMoving": False}, 10, 0.40)
    for state, gait in t.get("states", STATES).items():
        for level, tier in tiers:
            stem = f"{'walk' if state == 'movement' else state}_{low}"
            write(state, numbered(stem, level), f"{t['ride']}{gait}{tier}", active | {"isMoving": True, f"{name}Tier": str(level)}, 10, 0.40, sound=t.get("sound"))
        if t.get("slip"): write(state, f"slip_{low}", f"Bob_{name}Slip", active | {f"{name}Stall": True}, 20, 0.20)
    if t.get("held"):
        for state in ("idle", *STATES):      # also while moving: a rider who holds a movement key, after a fall say, still climbs on first
            write(state, f"mount_{low}", f"Bob_{name}Mount", active | {f"{name}Transition": "mount"}, 30, 0.10, once=True)
        write("idle", f"dismount_{low}", f"Bob_{name}Dismount", {f"{name}Active": False, f"{name}Transition": "dismount"}, 30, 0.10, once=True)
    if "coast" in t:      # gliding on after stopping, from the speed the rider had
        for gait in ("", "Run"):
            for level, tier in tiers:
                stem = f"coast_{low}{'_run' if gait else ''}"
                write("idle", numbered(stem, level), f"{t['coast']}{gait}{tier}", active | {f"{name}Coast": True, f"{name}CoastGait": gait or "walk", f"{name}Tier": str(level)}, 20, 0.20)
