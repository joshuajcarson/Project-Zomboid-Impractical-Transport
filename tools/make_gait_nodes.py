"""Writes every anim node of the transports into media/AnimSets/player (all but the hand-made bumped/fall_stilts.xml), and those of a zombie on stilts into media/AnimSets/zombie. The clips come from tools/blender/.
  python tools/make_gait_nodes.py [another AnimSets folder]      check_repo.py compares what it writes there with the committed nodes
A folder is a state of the engine: idle, movement (walking), run, sprint; turning, turningIdle180 and turningMovement180 (turning round); climbfence; bumped (a fall); getup (up again after it, or after sitting); sitonground, sitonground-sitting and sitext (sitting down on the ground, resting there, the game's fidgets meanwhile); actions (laid
over the others while the rider reads, eats or loots); emote (the game's signs on a held ride); maskingleft (the layer for the left hand, on stilts and aiming skates for the legs). A node plays when its conditions hold and beats nodes of a lower priority; ours stay just under the Bicycle mod's
(100 and up), so whoever rides a bicycle looks like it. The conditions are variables that ImpracticalTransport.lua sets: <Name>Active, <Name>Tier ("0" full pace,
"1" and "2" slower, "3" fast, "4" stuck in loose ground), <Name>Stall (a slip), <Name>Transition ("mount", "dismount", "getup", "pickup", "laydown", on stilts also "climb"), RideSpeed (how fast the riding clips play, read when a node starts), SkatesCoast and SkatesCoastGait, RideFall (the Name of the ride a fall would be from), RideGetUp (the same, only after such a fall, or on stilts after a drop that ends face down; <Name>Rest after sitting on the ground with a held ride), LeftHandMask ("stilts", "skates"), TrikePushed and TrikePushing ("walk" or "Run"; the friend also "heave"), TrikeLetGo (the friend has let go); the rest are the engine's own.
A clip answers with RideStep=true each time a foot, wheel or spring comes round: ImpracticalTransportSounds.lua plays the sound."""
import pathlib, sys
PLAYER = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1] / "Contents/mods/ImpracticalTransport/42/media/AnimSets") / "player"
RIDE, SNEAK, SPECIAL, TRANSITION = 80, 82, 85, 90      # priorities: riding and standing; the same while sneaking; slips, glides, turns, fences and reading; getting on and off
STATES = {"movement": "", "run": "Run", "sprint": "Run"}      # moving states -> clip suffix of the gait
TIERS = ("", "T1", "T2")                                      # clip suffix of each <Name>Tier
# steps: where in the ride clip RideStep is set (the pogo touches down at 0.83, the tricycle squeaks once a round, the others go round twice)
TRANSPORTS = {
    "Pogo": dict(ride="Bob_PogoHop", idle="Bob_PogoIdle", states=STATES | {"sprint": "Sprint"}, steps=(0.83,), turn="Bob_PogoTurn", held=True),
    "Trike": dict(ride="Bob_TrikeRide", idle="Bob_TrikeIdle", steps=(0.05,), turn="Bob_TrikeTurn", held=True, slip=True),
    "Uni": dict(ride="Bob_UniRide", idle="Bob_UniIdle", steps=(0.25, 0.75), turn="Bob_UniTurn", held=True, slip=True),
    "Skates": dict(ride="Bob_SkateGlide", idle="Bob_SkateIdle", steps=(0.05, 0.55), turn="Bob_SkateTurn", tiers=TIERS + ("F", "S"), coast="Bob_SkateCoast"),
    "Stilts": dict(ride="Bob_StiltsWalk", idle="Bob_StiltsIdle", steps=(0.02, 0.52), turn="Bob_StiltsTurn", mounts=True),
}
# How a ride throws its rider (tools/blender/falls.py): the side they land on, and when in the clip they hit the ground and cry out. Stilts have fall_stilts.xml.
FALLS = {"Pogo": ("Back", 0.64), "Trike": ("Back", 0.60), "Uni": ("Front", 0.71), "Skates": ("Front", 0.28)}
# What a rider can do meanwhile: the game's own clips (named, not copied), but only the left arm and the head, the right hand stays on the transport.
MEANWHILE = {"read": "Bob_IdleReadBook", "eat": "Bob_IdleEating1Hand", "drink": "Bob_DrinkFromBottle"}
# The game's signs from the Q menu, which mostly use the left arm: on a held ride only that one and the head, or the ride swings away with the right hand. Speed as in the game's nodes; clapping and surrendering go on until the rider moves.
EMOTES = {"wavehi": ("Bob_EmoteWaveHi", 0.8), "wavehi02": ("Bob_EmoteWaveHi02", 0.8), "wavebye": ("Bob_EmoteWaveBye", 0.8), "thumbsup": ("Bob_EmoteThumbsUp", 0.8), "thumbsdown": ("Bob_EmoteThumbsDown", 1), "comefront": ("Bob_Signal_1H_ComeFront", 1.04),
          "comehere": ("Bob_EmoteComeHere", 0.8), "comehere02": ("Bob_EmoteComeHere02", 0.8), "followme": ("Bob_EmoteFollowMe", 0.8), "insult": ("Bob_EmoteInsult", 0.8), "moveout": ("Bob_Signal_1H_MoveOut", 1.04), "stop": ("Bob_EmoteStop", 0.8),
          "stop02": ("Bob_EmoteStop02", 0.8), "surrender": ("Bob_EmoteSurrender", 0.48), "ceasefire": ("Bob_Signal_1H_CeaseFire", 0.8), "clap": ("Bob_EmoteClap", 0.8, 0.17, 0.7), "clap02": ("Bob_EmoteClap02", 0.8, 0.21, 0.66), "signalfire": ("Bob_Signal_1H_Fire", 1),
          "followbehind": ("Bob_Signal_1H_FollowBehind", 1.36), "freeze": ("Bob_Signal_1H_Freeze", 0.8), "no": ("Bob_EmoteNo", 0.8), "saluteformal": ("Bob_EmoteSalute_Formal", 0.8), "salutecasual": ("Bob_EmoteSalute_Casual", 0.8), "shrug": ("Bob_EmoteShrug", 0.8),
          "thankyou": ("Bob_EmoteThankYou", 0.8), "undecided": ("Bob_EmoteUndecided", 0.8), "yes": ("Bob_EmoteYes", 0.8), "signalok": ("Bob_Signal_1H_OK", 0.8), "shout": ("Bob_EmoteShout", 0.8)}
LEFT_ARM = ("Bip01_L_Clavicle", "Bip01_Head", "Bip01_Prop2")
NOTHING = ("Bip01_DressBack",)      # a node limited to this bone leaves the pose below it as it is


def write(folder, name, clip, conditions, priority, blend, once=False, spin=False, events=(), bones=(), speed=None, twists=True, blends={}, loops=True, out=None, rank=None):
    """conditions: {variable: True, False, a string, or ("LESS" or "GTR", number) or ("STRNEQ", a string)}, or a list of these: any of them; events: (name, "Start", "End" or a share of the clip, value);
    spin: the clip turns the rider; bones: the only bones the clip moves (with all below them, or with a ! alone); blends: {the node after: another blend time into that one}; loops=False: the clip carries the rider and then stays on its last pose (a looping one starts over before its variable is cleared); twists=False: the chest does not turn towards where the character wants to go."""
    # rank: which nodes play at all; the best ones, all of them if several are equal in rank and in the number of conditions. priority then says whose bones win.
    lines = [f"<m_Name>{name}</m_Name>", f"<m_AnimName>{clip}</m_AnimName>", f"<m_Priority>{priority}</m_Priority>", f"<m_ConditionPriority>{priority if rank is None else rank}</m_ConditionPriority>"]
    if spin: lines += ["<m_DeferredBoneName>Bip01</m_DeferredBoneName>", "<m_deferredBoneAxis>Z</m_deferredBoneAxis>", "<m_useDeferedRotation>true</m_useDeferedRotation>"]
    elif not once: lines.append("<m_deferredBoneAxis>Y</m_deferredBoneAxis>")      # the axis along which the clip carries the rider
    if once or not loops: lines.append("<m_Looped>false</m_Looped>")
    if spin or not once: lines.append("<m_SyncTrackingEnabled>false</m_SyncTrackingEnabled>")
    if not twists: lines.append("<m_maxTorsoTwist>0.00</m_maxTorsoTwist>")
    if speed: lines.append(f"<m_SpeedScale>{speed if isinstance(speed, str) else format(speed, '.2f')}</m_SpeedScale>")
    lines.append(f"<m_BlendTime>{blend:.2f}</m_BlendTime>")
    if out: lines.append(f"<m_BlendOutTime>{out:.2f}</m_BlendOutTime>")      # how long it lasts under the next one, which fades in at its own pace
    either = conditions if isinstance(conditions, list) else [conditions]
    for variable, value in [pair for n, group in enumerate(either) for pair in ([("", ("OR", ""))] if n else []) + list(group.items())]:
        if not variable: lines += ["<m_Conditions>", "\t<m_Type>OR</m_Type>", "</m_Conditions>"]; continue
        kind, tag, text = ("BOOL", "m_Value", str(value).lower()) if isinstance(value, bool) else (value[0], "m_Value", value[1]) if isinstance(value, tuple) else ("STRING", "m_StringValue", value)
        lines += ["<m_Conditions>", f"\t<m_Name>{variable}</m_Name>", f"\t<m_Type>{kind}</m_Type>", f"\t<{tag}>{text}</{tag}>", "</m_Conditions>"]
    for event, at, value in events:
        when = f"<m_Time>{at}</m_Time>" if isinstance(at, str) else f"<m_TimePc>{at}</m_TimePc>"
        lines += ["<m_Events>", f"\t<m_EventName>{event}</m_EventName>", f"\t{when}", f"\t<m_ParameterValue>{value}</m_ParameterValue>", "</m_Events>"]
    for after, seconds in blends.items(): lines += ["<m_Transitions>", f"\t<m_Target>{after}</m_Target>", f"\t<m_blendInTime>{seconds:.2f}</m_blendInTime>", "</m_Transitions>"]
    for bone in bones: lines += ["<m_SubStateBoneWeights>", f"\t<boneName>{bone.rstrip('!')}</boneName>", *(["\t<includeDescendants>false</includeDescendants>"] if bone.endswith("!") else []), "</m_SubStateBoneWeights>"]
    text = '<?xml version="1.0" encoding="utf-8"?>\n<animNode>\n' + "".join(f"\t{line}\n" for line in lines) + "</animNode>\n"
    (PLAYER / folder).mkdir(parents=True, exist_ok=True); (PLAYER / folder / f"{name}.xml").write_text(text, encoding="utf-8", newline="\n"); print("wrote", folder, name)


for name, t in TRANSPORTS.items():
    low, active = name.lower(), {f"{name}Active": True}
    tiers = list(enumerate(t.get("tiers", TIERS)))
    numbered = lambda stem, level: stem if level == 0 else f"{stem}_t{level}"
    write("idle", f"idle_{low}", t["idle"], active | {"isMoving": False}, RIDE, 0.40)
    # the game's own variable; at a run it does not sneak. Up to the ankles in sand (tier 4) nobody does
    write("idle", f"idle_{low}_sneak", f"{t['idle']}Sneak", active | {"isMoving": False, "sneaking": True}, SNEAK, 0.40)
    for level, tier in tiers:
        if tier != "S":
            write("movement", numbered(f"walk_{low}_sneak", level), f"{t['ride']}Sneak{tier}", active | {"isMoving": True, "sneaking": True, f"{name}Tier": str(level)}, SNEAK, 0.40, speed="RideSpeed",
                  events=[("SetVariable", at, "RideStep=true") for at in t["steps"]])
    for state, gait in t.get("states", STATES).items():
        for level, tier in tiers:
            stem = f"{'walk' if state == 'movement' else state}_{low}"
            write(state, numbered(stem, level), f"{t['ride']}{gait}{tier}", active | {"isMoving": True, f"{name}Tier": str(level)}, RIDE, 0.40, speed="RideSpeed", events=[("SetVariable", at, "RideStep=true") for at in t["steps"]])
        if t.get("slip"): write(state, f"slip_{low}", f"Bob_{name}Slip", active | {f"{name}Stall": True}, SPECIAL, 0.20)
    for side, twist in (("L", ("LESS", 0)), ("R", ("GTR", 0))):
        write("turning", f"turn_{low}_{side}", f"{t['turn']}90{side}", active | {"isMoving": False, "targetTwist": twist}, SPECIAL, 0.10, once=True, spin=True)
        for state in ("turningIdle180", "turningMovement180"): write(state, f"turn_{low}_{side}", f"{t['turn']}180{side}", active | {"targetTwist": twist}, SPECIAL, 0.10, once=True, spin=True)
    write("turning", f"turn_{low}_moving", t["idle"], active | {"isMoving": True}, SPECIAL, 0.10, bones=NOTHING)
    if t.get("held") or t.get("mounts"):
        for state in ("idle", *STATES):      # also while moving: a rider who holds a movement key, after a fall say, still climbs on first
            write(state, f"mount_{low}", f"Bob_{name}Mount", active | {f"{name}Transition": "mount"}, TRANSITION, 0.20, once=True)
        write("idle", f"dismount_{low}", f"Bob_{name}Dismount", {f"{name}Active": False, f"{name}Transition": "dismount"}, TRANSITION, 0.10, once=True)
    if t.get("held"):
        for action, clip in MEANWHILE.items(): write("actions", f"{action}_{low}", clip, active | {"PerformingAction": action}, SPECIAL, 0.30, bones=LEFT_ARM, speed=0.8)
    if "coast" in t:      # gliding on after stopping, from the speed the rider had
        for gait in ("", "Run"):
            for level, tier in tiers:
                stem = f"coast_{low}{'_run' if gait else ''}"
                write("idle", numbered(stem, level), f"{t['coast']}{gait}{tier}", active | {f"{name}Coast": True, f"{name}CoastGait": gait or "walk", f"{name}Tier": str(level)}, SPECIAL, 0.20, speed="RideSpeed",
                      events=[("SetVariable", at, "RideStep=true") for at in ((0.3, 0.65) if gait else (0.4,))], loops=False)      # the wheels still roll; not near the start, where the last push still sounds

for emote, (clip, speed, *claps) in EMOTES.items():
    lasts = bool(claps) or emote == "surrender"
    write("emote", f"ride_{emote}", clip, [{"emote": emote} | rides for name, t in TRANSPORTS.items() if t.get("held") for rides in ({f"{name}Active": True}, {f"{name}Transition": "dismount"}, {f"{name}Transition": "laydown"})], RIDE, 0.50, once=not lasts, speed=speed, bones=("Bip01_L_Clavicle", "Bip01_Head"),
          events=[("EmoteLooped" if lasts else "EmoteFinishing", "End", "")] + [("PlaySoundNoBlend", at, "EmoteClapping") for at in claps])

# A friend pushes a tricycle. The rider needs no key: a clip carries whoever plays it, also in the idle state.
for state in ("idle", *STATES):
    for gait in ("walk", "Run"):
        write(state, f"pushed_trike_{gait.lower()}", f"Bob_TrikePushed{gait.replace('walk', '')}", {"TrikeActive": True, "TrikePushed": gait}, SPECIAL, 0.25, events=[("SetVariable", 0.05, "RideStep=true")])      # one squeak a round, about as often as when pedalled
        write(state, f"push_trike_{gait.lower()}", f"Bob_TrikePush{gait.replace('walk', '')}", {"TrikePushing": gait}, SPECIAL, 0.25, twists=False)      # in idle: the keys are released, the tricycle still rolls
    if state != "idle": write(state, "push_trike_heave", "Bob_TrikeHeave", {"isMoving": True, "TrikePushing": "heave"}, SPECIAL, 0.25, twists=False)
# On the rider's screen the friend is held in place, but the game wants to turn them back to where the network has them: no turning clip over the push, no twisted back.
for state in ("turning", "turningMovement180"):
    for push, clip in (("walk", "Bob_TrikePush"), ("Run", "Bob_TrikePushRun"), ("heave", "Bob_TrikeHeave")):
        write(state, f"push_trike_{push.lower()}", clip, {"TrikePushing": push}, SPECIAL, 0.10, bones=NOTHING, twists=False)
# A friend who lets go stands there until their true place has arrived.
for state in ("idle", *STATES): write(state, "let_go_trike", "Bob_Idle", {"TrikeLetGo": True}, TRANSITION, 0.25, twists=False)
for state in ("turning", "turningIdle180", "turningMovement180"): write(state, "let_go_trike", "Bob_Idle", {"TrikeLetGo": True}, TRANSITION, 0.10, bones=NOTHING, twists=False)

for name, (lands_on, hit) in FALLS.items():      # the events are the ones of the game's own fall nodes: the engine waits for them
    write("bumped", f"fall_{name.lower()}", f"Bob_{name}Fall", {"RideFall": name, "BumpDone": False, "BumpFall": True}, RIDE, 0.10, once=True,
          events=[(f"FallOn{lands_on}", 0.5, "true"), ("PlaySound", hit, "FallLight"), ("PlayerVoiceSound", hit, "PainFromFallLow"), ("SetVariable", "End", "BumpFallAnimFinished=true")])

# From the ground with the interact key: the ride comes up with the rider, who then gets on; and the same way back.
for name in ("Pogo", "Uni"):
    low = name.lower()
    for state in ("idle", *STATES): write(state, f"pickup_{low}", f"Bob_{name}PickUp", {f"{name}Active": True, f"{name}Transition": "pickup"}, TRANSITION, 0.05, once=True)
    write("idle", f"laydown_{low}", f"Bob_{name}LayDown", {f"{name}Active": False, f"{name}Transition": "laydown"}, TRANSITION, 0.10, once=True, blends={"Idle": 0.5}, out=0.5)      # and stands up

# The vehicle lies beside the rider until they take it up. On skates the rider comes up on the wheels, not on the soles.
for name in ("Pogo", "Trike", "Uni", "Skates"):
    write("getup", f"getup_{name.lower()}", f"Bob_{name}GetUp", {"RideGetUp": name}, RIDE, 0.10, once=True)
# Sitting on the ground, the game's way to rest: on the tricycle itself, or with the ride lying beside the rider. The engine waits for SitGroundStarted.
for name in ("Pogo", "Trike", "Uni"):
    low, active = name.lower(), {f"{name}Active": True}
    write("sitonground", f"rest_{low}_in", f"Bob_{name}RestIn", active, RIDE, 0.20, once=True, events=[("SitGroundStarted", "End", "")] + ([("PlaySound", 0.9, "SurfaceSitDown")] if name != "Trike" else []))      # on the tricycle nobody sits down
    write("sitonground-sitting", f"rest_{low}", f"Bob_{name}Rest", active, RIDE, 0.30)
    write("actions", f"busy_{low}", "Bob_IdleLooting_Mid", active | {"sitonground": True}, SNEAK, 0.20, bones=LEFT_ARM, speed=0.8)      # whatever they do there, reading and eating aside
    write("actions", f"belt_{low}", "Bob_IdleLooting_Mid", active | {"sitonground": True, "PerformingAction": "DetachItem"}, SNEAK + 1, 0.20, bones=LEFT_ARM, speed=0.8, events=[("detachConnect", 0.4, "")])      # the action ends with this event of the game's own clip
    write("sitext", f"rest_{low}", f"Bob_{name}Rest", active, SPECIAL, 0.10, once=True, events=[("ExtFinishing", 0.5, "")], bones=NOTHING)      # the game's fidgets would take the hands off the grips
    write("getup", f"rest_{low}_out", f"Bob_{name}RestOut", {"RideGetUp": f"{name}Rest"}, RIDE, 0.10, once=True, out=0.40)
write("getup", "rest_skates_out", "Bob_SkatesRestOut", {"RideGetUp": "SkatesRest"}, RIDE, 0.20, once=True)
# On stilts the rider clambers up as when putting them on: the game's own get-up ends on the ground, and the rider would float up from there. Without them it is the right one.
write("getup", "clamber_stilts", "Bob_StiltsMount", {"RideGetUp": "Stilts", "StiltsActive": True}, RIDE, 0.10, once=True)
for state in ("idle", *STATES): write(state, "climb_stilts", "Bob_StiltsClimb", {"StiltsActive": True, "StiltsTransition": "climb"}, TRANSITION, 0.20, once=True)      # from standing on the floor, after sitting

# Off the stilts the rider lies on the belly: the game's own clip gets them up.
write("idle", "getup_stilts", "Bob_GetUp_Front", {"StiltsActive": False, "StiltsTransition": "getup"}, TRANSITION, 0.10, once=True)

# Aiming and swinging on stilts and skates: the game's own clips for everything above the hips, ours for the legs and the height, on the layer the game has for bags in the left hand.
# They are there at once: while they blend in, the game's pose below already stands on the ground.
for name, clip, moving, other in (("aim_stilts", "Bob_StiltsIdle", False, "strafe_stilts"), ("strafe_stilts", "Bob_StiltsWalk", True, "aim_stilts"),
                                  ("aim_skates", "Bob_SkateIdle", False, "strafe_skates"), ("strafe_skates", "Bob_SkateShuffle", True, "aim_skates")):
    legs = name.split("_")[1]
    write("maskingleft", name, clip, {f"{legs.title()}Active": True, "LeftHandMask": legs, "isMoving": moving}, RIDE, 0.01, blends={other: 0.25}, bones=("Bip01!", "Bip01_Pelvis!", "Bip01_L_Thigh", "Bip01_R_Thigh"))

# The game's stomp moves only what is above the hips on that layer: the kick is ours, at the pace of its node.
for ride, clip in (("Stilts", "Bob_StiltsStomp"), ("Skates", "Bob_SkateStomp")):
    write("maskingleft", f"stomp_{ride.lower()}", clip, {f"{ride}Active": True, "LeftHandMask": ride.lower(), "StompAnim": True, "isMoving": False}, SPECIAL, 0.01, once=True, speed=1.28, bones=("Bip01!", "Bip01_Pelvis!", "Bip01_L_Thigh", "Bip01_R_Thigh"))

# The game's own looting nodes take the whole body and the height, over that layer: these are the same clips without that. Low places are left to the game.
for name, clip, position, priority in (("loot_stilts", "Bob_IdleLooting_Mid", ("STRNEQ", "Low"), RIDE), ("loothigh_stilts", "Bob_IdleLooting_High", "High", SPECIAL)):
    write("actions", name, clip, {"StiltsActive": True, "PerformingAction": "Loot", "LootPosition": position}, priority, 0.20, speed=0.8)

# Stilts stride over a low fence. The engine waits for the variables these events set, the same ones the game's own climbing nodes set.
write("climbfence", "over_stilts_start", "Bob_StiltsOverStart", {"StiltsActive": True, "ClimbFenceStarted": False}, SPECIAL, 0.05, once=True,
      events=[("VaultOverStarted", "Start", ""), ("SetVariable", "End", "ClimbFenceStarted=true")])
write("climbfence", "over_stilts", "Bob_StiltsOver", {"StiltsActive": True, "ClimbFenceStarted": True, "ClimbFenceFinished": False}, SPECIAL, 0.05, once=True,
      events=[("SetVariable", 0.5, "RideStep=true"), ("SetVariable", 0.95, "ClimbFenceFinished=true"), ("SetCollidable", 0.9, "true")])

# A player who dies infected on stilts rises on them: ImpracticalTransportZombies.lua sets StiltsZombie. Skates need nothing here: they stand on the ground.
ZOMBIE, tall = "../zombie/", {"StiltsZombie": True}
def zombie(state, name, clip, conditions={}, blend=0.35, **more): write(ZOMBIE + state, f"stilts_{name}", f"Bob_Stilts{clip}", tall | conditions, RIDE, blend, **more)
# Standing and walking: ours alone, at one pace, whatever the zombie's own was.
steps = [("Footstep", at, "walk") for at in (0.02, 0.52)]
zombie("idle", "stand", "ZombieIdle"); zombie("pathfind", "stand", "ZombieIdle", {"bMoving": False})
for state, clip, moving in (("walktoward", "ZombieWalk", {}), ("walktoward-network", "ZombieWalk", {}), ("pathfind", "ZombieWalk", {"bMoving": True}), ("lunge", "ZombieReach", {}), ("lunge-network", "ZombieReach", {})):
    zombie(state, "walk", clip, moving, events=steps)
# What they do standing. The engine waits for the events of the game's own nodes here, so those have to play too: a rank of 0 and as many conditions as they have make a tie, and all that tie play.
# Our priority puts our clip on top, and it has to outlast theirs on the way out: they stand on the ground (an engine rule: only a layer of its own could leave the game's arms showing, and action groups are not read from mods).
START = {"AttackOutcome": "start"}
for state in ("attack", "attack-network"):
    zombie(state, "grace", "ZombieReachIdle", START | {"targetSeenTime": ("LESS", 0.5), "bHasTarget": True}, 0.20, rank=0, out=0.30)
    zombie(state, "bite", "ZombieBite", START | {"targetSeenTime": ("GTR", 0.5)}, 0.10, once=True, rank=0, out=0.30)
    zombie(state, "bite_end", "ZombieBiteEnd", {}, 0.05, once=True, rank=0, out=0.30)
zombie("face-target", "face", "ZombieReachIdle", {"isturning": False}, 0.20, rank=0, out=0.30)
zombie("face-target", "face_turning", "ZombieReachIdle", {"isturning": True, "useRagdollVehicleCollison": False}, 0.20, rank=0, out=0.30)
zombie("turnalerted", "turn", "ZombieIdle", once=True, rank=0, out=0.30)      # once: for a sound straight ahead the game has no condition, so ours plays alone, and the state ends with its clip
zombie("thump", "bang", "ZombieBang", {}, 0.20, rank=0, out=0.30)
for state in ("attackvehicle", "attackvehicle-network"):
    zombie(state, "bite", "ZombieBang", {}, 0.20, rank=0, out=0.30); zombie(state, "bang", "ZombieBang", {"bPassengerExposed": False}, 0.20, rank=0, out=0.30)
zombie("hitreaction", "hit", "ZombieStagger", {}, 0.10, once=True, rank=0, out=0.30)
# From behind the game asks for one thing more. A few of its reactions have no such version, and there ours plays alone: hence the events.
zombie("hitreaction", "hit_behind", "ZombieStagger", {"FromBehind": True}, 0.10, once=True, rank=0, out=0.30, events=[("FallOnFront", "Start", "false"), ("SetState", "Start", "")])
# A step back from a belly shot has two conditions from the front and four from behind: ours instead of both, with their events.
for name, reaction in (("hit_belly", "ShotBellyStep"), ("hit_belly_behind", "ShotBellyStepBehind")):
    zombie("hitreaction", name, "ZombieStagger", {"HitReaction": reaction}, 0.10, once=True, events=[("FallOnFront", "Start", "false"), ("CancelKnockDown", "Start", "true"), ("SetState", "Start", "")])
zombie("staggerback", "shoved", "ZombieStagger", {}, 0.10, once=True, events=[("SetState", "Start", "")])
# Down from their full height, wherever the game lets a standing one fall; its own falls start from the ground. Ours plays alone, so it has the events of the game's node (check_repo.py compares them):
# `down` for the states that knock down, not for `falldown`, which is on the floor when its clip ends.
LANDS, front, behind = 0.65, {"FromBehind": False}, {"FromBehind": True}
start, down, collide = ("SetState", "Start", ""), ("SetOnFloor", LANDS, "true"), ("Collide", 0.1, "")
cancel, keep, killed = ("CancelKnockDown", "Start", "true"), ("CancelKnockDown", "Start", "false"), ("KilledByAttacker", "Start", "")
def fall(onto, states, conditions, *events):
    for state in states: zombie(state, f"fall_{onto.lower()}", f"ZombieFall{onto}", conditions, 0.10, once=True, events=[("FallOnFront", "Start", str(onto == "Front").lower()), *events, ("PlaySound", LANDS, "BodyHitGround")])
for onto, hit in (("Back", front), ("Front", behind)):      # most fall away from the blow
    fall(onto, ("falldown", "falldown-headleft", "falldown-headright", "falldown-uppercut", "falldown-fakedead"), hit)
    fall(onto, ("vehicleCollision-falldown",), hit, down); fall(onto, ("falldown-knifedeath",), hit, ("PlayDeathSound", "Start", "")); fall(onto, ("falldown-speardeath1",), hit, killed)
    fall(onto, ("knockeddown-headLeft", "knockeddown-headRight", "knockeddown-uppercut"), hit, start, down, collide)
fall("Front", ("falldown-headtop",), {}); fall("Front", ("falldown-speardeath2",), {}, killed); fall("Front", ("knockeddown-headTop",), {}, start, down, collide)
fall("Back", ("staggerback-knockeddown",), {}, start, down); fall("Front", ("staggerback-knockeddown-fromBehind",), {}, down)
fall("Back", ("hitreaction-shothead-bwd",), {}, start, keep); fall("Front", ("hitreaction-shothead-fwd", "hitreaction-shothead-fwd02"), {}, start, cancel)
fall("Back", ("knockeddown-shotChestL", "knockeddown-shotChestR"), {}, start, down, cancel); fall("Back", ("knockeddown-shotShoulderL", "knockeddown-shotShoulderR"), {}, start, cancel)
for onto, hit in (("Front", front), ("Back", behind)): fall(onto, ("knockeddown-shotLegL", "knockeddown-shotLegR"), hit, start, down, keep)      # the leg goes from under it
# Up again, the poles under them.
for side, clip in (("Front", "Mount"), ("Back", "Heave")): zombie(f"getup-fromOn{side}", "up", clip, {}, 0.20, once=True, events=[("SetOnFloor", 0.5, "false"), ("IsAlmostUp", 0.7, "")])
# A low fence is one tall step for them too, and never a trip.
zombie("climbfence", "over_start", "OverStart", {"ClimbFenceStarted": False}, 0.05, once=True, events=[("SetVariable", "End", "ClimbFenceStarted=true")])
zombie("climbfence", "over", "Over", {"ClimbFenceStarted": True}, 0.05, once=True, events=[("SetVariable", 0.95, "ClimbFenceFinished=true")])
