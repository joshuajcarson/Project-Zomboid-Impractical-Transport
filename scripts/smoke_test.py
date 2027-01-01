"""Smoke test for the mod, reusing the launch and login code of the project-zomboid-rl-based-players repo (PZ_RL_REPO).
  python scripts/smoke_test.py static          files only, no game
  python scripts/smoke_test.py server          + boot a dev server with the mod, scan its log for errors
  python scripts/smoke_test.py play [--keep]   + a rendered client logs in and rides every transport; --keep leaves the game open for the other helpers and for you
                                               --keys also presses REAL keys: run, sprint, riding on while reading, stilts at a fence, skates on stairs, in a fight and in the rain (needs the game window in front, do not touch the keyboard)
                                               --lose instead removes a riding, a fall and a get-up clip from the client's copy, as the game's lost-animation bug does, and checks that the rider recovers
PZ_EXTRA_MODS=<mod folder>;<mod folder> (those with the 42.x folders in them) loads other mods next to ours, to see whether they get along.
Any stage takes --no-static (load the game anyway, to see what it says about missing assets). Stages run in order and stop at the first failure. Exit 0 = pass.
Stop everything afterwards: python <RL repo>/scripts/cleanup.py"""
import os, pathlib, re, shutil, subprocess, sys, time
import game, pc
from game import ROOT, RL

MOD_ID = "ImpracticalTransport"
MOD = ROOT / "Contents/mods" / MOD_ID
ITEMS = ["PogoStick", "Tricycle", "Unicycle", "RollerSkates", "Stilts"]
ERR = re.compile(r"ERROR|Exception|WARN.*(script|model|texture)", re.I)

def fail(msg): print("FAIL", msg); sys.exit(1)

def static():
    ver = MOD / "42"
    for f in (ver / "mod.info", MOD / "common" / "mod.info"):
        f.exists() or fail(f"missing {f}")
    media = ver / "media"
    for s in (media / "scripts").rglob("*.txt"):
        text = s.read_text(encoding="utf-8")
        for mesh in re.findall(rf"mesh\s*=\s*(\S*{MOD_ID}\S*?),", text):   # vanilla assets live in the game, only check ours
            any((media / "models_X" / f"{mesh}{ext}").exists() for ext in (".X", ".x", ".fbx")) or fail(f"{s.name}: missing models_X/{mesh}")
        for tex in re.findall(rf"texture\s*=\s*(\S*{MOD_ID}\S*?)\s*,", text):
            (media / "textures" / f"{tex}.png").exists() or fail(f"{s.name}: missing textures/{tex}.png")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "check_repo.py")]).returncode and fail("scripts/check_repo.py failed (see above)")      # the same checks CI runs
    pc.selftest(); print("static ok")

def extra_mods():
    """{mod id: folder} of PZ_EXTRA_MODS."""
    folders = [pathlib.Path(f) for f in os.environ.get("PZ_EXTRA_MODS", "").split(";") if f]
    return {re.search(r"(?m)^id=(\S+)", max(f.glob("42*/mod.info")).read_text(encoding="utf-8"))[1]: f for f in folders}

WORLD = "impractical"      # a world of our own on the RL harness's server, without any zombies: they ate two testers. The harness's own world needs its zombies

def write_world():
    """Our world's settings: the harness's, with our mods, real time (so noon stays noon for the whole run) and nobody but the players."""
    folder = RL / ".pzdata/Server"
    ini = re.sub(r"(?m)^Mods=.*$", f"Mods={';'.join(['RLBridge', MOD_ID, *extra_mods()])}", (folder / "rl.ini").read_text(encoding="utf-8"))
    (folder / f"{WORLD}.ini").write_text(ini, encoding="utf-8")
    sandbox = (folder / "rl_SandboxVars.lua").read_text(encoding="utf-8")
    for name, value in {"DayLength": "27", "Zombies": "6", "PopulationMultiplier": "0.0", "PopulationStartMultiplier": "0.0", "PopulationPeakMultiplier": "0.0"}.items():
        sandbox, found = re.subn(rf"(?m)^(\s*{name} = )[\d.]+", rf"\g<1>{value}", sandbox)
        found == 1 or fail(f"the harness's sandbox settings have {found} lines for {name}")
    (folder / f"{WORLD}_SandboxVars.lua").write_text(sandbox, encoding="utf-8")

server_log = None
def server_errors():
    """The mod's errors in the log of the server that this run started."""
    lines = server_log.read_bytes().replace(b"\x00", b"").decode("utf-8", "replace").splitlines() if server_log else []
    ours = re.compile("|".join([MOD_ID, "Impractical Transport", *ITEMS]), re.I)
    return [l for l in lines if ours.search(l) and (ERR.search(l) or "loot list not found" in l)]

def stage_server():
    rc = subprocess.run([sys.executable, str(RL / "scripts" / "track_game_version.py")], cwd=RL).returncode
    rc and print("WARN game classes the RL harness depends on changed (see its docs/version-notes.md); results may be unreliable")
    for dst in (RL / ".pzdata" / "mods", RL / ".pzclient" / "mods"):
        dst.mkdir(parents=True, exist_ok=True)
        for mod_id, folder in {MOD_ID: MOD, **extra_mods()}.items():
            shutil.rmtree(dst / mod_id, ignore_errors=True); shutil.copytree(folder, dst / mod_id)
    from pzrl.launcher import kill_stale, _ps, LOGS
    kill_stale(); pc.start_watch()
    (RL / f".pzdata/Saves/Multiplayer/{WORLD}/map/1000/1439.bin").unlink(missing_ok=True)      # the daycare's chunk is made anew: check_placed must not see what an earlier run left or took there
    subprocess.run(["powershell", "-NoProfile", "-File", str(RL / "scripts" / "install-mods.ps1"), "-ServerName", WORLD], check=True)      # only copies the harness's own mod
    write_world()      # after it: with no list it empties ours
    LOGS.mkdir(exist_ok=True)
    log = LOGS / f"smoke-server-{time.strftime('%Y%m%d-%H%M%S')}.log"
    _ps(["-File", str(RL / "scripts" / "start-server.ps1"), "-ServerName", WORLD, "-JavaAgent", str(RL / "agent" / "rl-agent.jar"),
         "-ChannelPort", "17600", "-Dev"], stdout=open(log, "wb"), stderr=subprocess.STDOUT)
    deadline = time.time() + 900
    while time.time() < deadline:
        text = log.read_bytes().replace(b"\x00", b"").decode("utf-8", "replace")
        if "*** SERVER STARTED" in text: break
        time.sleep(5)
    else: fail(f"server did not start, see {log}")
    global server_log; server_log = log
    bad = server_errors()
    re.search(r"required mod .* not found", text) and fail(f"server could not find a mod in its list, see {log}")
    re.search(rf"loading {MOD_ID}", text) or fail(f"server never loaded {MOD_ID}, see {log}")
    bad and fail("mod errors in server log:\n" + "\n".join(bad[:10]))
    print("server ok, log", log)

def expect_log(start, text, message):
    """Fails unless the client log has `text` after position `start` (a len(game.log()) from before the action)."""
    text in game.log()[start:] or fail(f"{message} (not in the client log: {text})")

def undress():
    """Off every ride and rid of it, whatever an earlier run left: the account persists. Never empty the hands directly on the client: the server keeps its own hand slot, and once the two disagree no equip action works."""
    game.bot("smokeunequipaction"); time.sleep(4)
    for item in ITEMS: game.bot("smokeunwear", item); game.take(item); game.bot("smokeclear", item)

def join():
    """Starts a client and leaves the tester dressed, healthy and alone at the arena, with nothing of ours in the pack."""
    from pzrl.launcher import _ps, LOGS
    client = _ps(["-File", str(RL / "scripts" / "start-client.ps1"), "-Small", "-User", game.USER, "-Pass", game.USER, "-Hash", "0"],
        stdout=open(LOGS / f"smoke-client-{time.strftime('%Y%m%d-%H%M%S')}.log", "wb"), stderr=subprocess.STDOUT, env=dict(os.environ, RL_AGENT_JAR=str(RL / "agent" / "rl-agent-client.jar")))
    deadline = time.time() + 600
    while time.time() < deadline:
        try: at = game.pos(); break
        except (StopIteration, TimeoutError):
            client.poll() is None or fail("the game client exited before joining (out of memory? see the newest smoke-client log and hs_err_pid*.log in the game folder)")
    else: fail("client never appeared in the world")
    game.server("zclear", round(at["x"]), round(at["y"]), 80)      # a new tester appears anywhere: one was killed before it had god mode
    time.sleep(20)      # let the world settle before touching the character
    game.load_bot()
    game.bot("god", 1); game.server("admin", game.USER)      # admin: for the chat commands
    game.teleport("dirt_field")
    undress()
    for thing in ("Book", "BaseballBat"): game.chat(f"/removeitem Base.{thing} 0"); time.sleep(1)      # from an earlier run that stopped halfway
    game.nothing_left(); game.dress()
    game.server("settime", 12); game.server("corpses", game.PLACES["dirt_field"]["x"], game.PLACES["dirt_field"]["y"], 25, 1); game.chat("/stopweather"); time.sleep(3)
    game.server("heal", game.USER); game.bot("smokereset"); time.sleep(3)      # sore from an earlier run that stopped halfway
    print("conditions:", game.bot("smokecheck"))
    game.bot("smokecalm", 1)      # random slips and falls would spoil the speed readings

def ride_speed(item, walking, most):
    """Rides 12 tiles: as fast as the mod expects (30%), and at most this share of walking."""
    game.server("heal", game.USER); time.sleep(2)      # a tired rider is slower and plays other clips
    v = game.cruise(12); want, pace = game.expected()
    print(f"{item}: {v:.2f} tiles/s ({v / walking:.0%} of walking), mod expected {want:.2f} on ground {pace['ground']}")
    want > 0 and abs(v - want) <= 0.3 * want or fail(f"{item} moves at {v:.2f} tiles/s but the mod expects {want:.2f}")
    v < walking * most or fail(f"{item} is not slow enough against walking")
    return v

def sneaks(low):
    """Sneaking on a ride has clips of its own, standing and moving."""
    start = len(game.log()); game.bot("smokesneak", 1); time.sleep(1); game.walk(8); time.sleep(3); game.stop(); game.bot("smokesneak", 0)
    for gait in ("idle", "walk"): expect_log(start, f"{gait}_{low}_sneak", f"sneaking on a ride does not hunch the rider ({low}, {gait})")

def check_held(item, name, walking):
    """On, ride, slip, fall, on again, off. name: the Lua's name of the profile."""
    low = name.lower(); mount = f"mount_{low}/Bob_{name}Mount"
    game.give(item); game.bot("smokenode", 6000)
    start = len(game.log()); game.ride(item)
    expect_log(start, mount, f"the {item} mount clip never played")
    ride_speed(item, walking, 0.97); sneaks(low)
    game.bot("smokeemote", "wavehi"); time.sleep(0.7); waves = game.bot("smokewhere"); time.sleep(3)
    "Node: ride_wavehi" in waves or fail(f"waving on the {item} swings it away with the right hand: {waves}")
    game.bot("smokeemote", "surrender"); time.sleep(1); game.bot("smokeunequipaction"); time.sleep(0.5); off = game.bot("smokewhere"); time.sleep(4); game.ride(item)
    "Node: ride_surrender" in off and "Node: surrender" not in off or fail(f"getting off the {item} while surrendering swings it over the head: {off}")
    if name != "Pogo":
        start = len(game.log()); game.walk(-12); time.sleep(2); game.bot("smokeslip"); time.sleep(3)
        expect_log(start, f"slip_{low}/Bob_{name}Slip", f"the {item} slip clip never played")
    start = len(game.log()); game.walk(-12); time.sleep(2); game.bot("smokestumble"); time.sleep(8); game.stop()
    expect_log(start, "ImpracticalTransport stumble", "the forced fall never ran")
    expect_log(start, f"fall_{low}/Bob_{name}Fall", f"the {item} fall clip never played")
    expect_log(start, f"getup_{low}/Bob_{name}GetUp", f"the {item} get-up clip never played, so the ride sinks into the floor")
    expect_log(start, mount, f"the rider did not mount the {item} again after a fall")
    start = len(game.log()); game.bot("smokesit", 1); time.sleep(4); sat = game.bot("smokewhere"); game.bot("smokefiddle", 2); time.sleep(3); quiet = game.log()[start:]
    game.chat(f'/additem "{game.USER}" Base.Hammer'); time.sleep(3); start_belt = len(game.log()); game.bot("smokedetach", "Hammer"); time.sleep(4); belt = game.log()[start_belt:]; game.chat("/removeitem Base.Hammer 0"); game.bot("smokesit", 0); time.sleep(5)
    "state=sitonground" in sat or fail(f"the test could not make the rider sit down: {sat}")
    rested = game.log()[start:]; f"getup_{low}/" in rested and fail(f"getting up from sitting plays the {item}'s get-up after a fall")
    expect_log(start, "DETACHED", f"taking something off the belt while resting with the {item} never ends")
    "riding=false" in belt and fail(f"taking something off the belt while resting takes the {item} away for a moment")
    "+Seated" in quiet or fail(f"a rider who rests with the {item} does not use the left arm")
    re.search(r" sit_(action|loop)", quiet) and fail(f"doing something while resting takes the rider off the {item} for a moment")
    all(f"{node}/" in rested for node in (f"rest_{low}_in", f"rest_{low}", f"rest_{low}_out")) or fail(f"sitting down on the ground, the {item} hangs in the hands instead of being rested on or laid down")
    (f"mount_{low}/" in rested) == (name != "Trike") or fail(f"after a rest the rider {'gets on the tricycle they already sit on' if name == 'Trike' else f'does not get on the {item} again'}")
    start = len(game.log()); game.put_away(item)      # like a player: a real unequip action has to finish while the transport's nodes are active
    expect_log(start, f"dismount_{low}/Bob_{name}Dismount", f"the {item} dismount clip never played")
    game.bot("smokehands") == "hands empty" or fail("unequip action never finished: hands still full")
    game.take(item); game.nothing_left()

def check_streak():
    """A fall tells how long the rider had kept going; the best is kept with the character, on the server too."""
    def fall():
        start = len(game.log()); game.bot("smokestumble"); time.sleep(8)
        told = re.search(r"ImpracticalTransport streak (\d+) best (\w+): (.*)", game.log()[start:]) or fail("a fall did not tell the time without falling")
        told[3].startswith(f"{told[1]} seconds") or fail(f"the time without falling reads badly: {told[3]}")
        return int(told[1]), told[2]
    with game.riding("RollerSkates"):
        game.bot("smokestumble"); time.sleep(8)      # a clean start
        begun = time.time(); game.walk(16); time.sleep(14); lasted = time.time() - begun; game.bot("smokenode", 600); start = len(game.log()); seconds, _ = fall()
        expect_log(start, "fall_skates/Bob_SkatesFall", "the skates' fall clip never played")
        game.stop(); game.walk(-16); time.sleep(12); again, best = fall(); game.stop()
    kept = game.server("lua", "return tostring(getOnlinePlayers():get(0):getModData().ImpracticalTransportBest.Skates)")["msg"]
    print(f"without falling: told {seconds} s after {lasted:.1f} s, best {best}, kept by the server: {kept}")
    abs(seconds - lasted) <= 2.5 or fail("the time without falling is wrong")
    best.isdigit() and int(best) >= seconds or fail("the best time was not remembered")
    str(max(int(best), again)) in kept or fail("the server does not know the best time, so it would be lost on leaving")
    game.give("PogoStick"); game.ride("PogoStick"); game.walk(14); time.sleep(13); game.stop()
    start = len(game.log()); game.bot("smokesit", 1); time.sleep(4); game.bot("smokesit", 0); time.sleep(5)
    "ImpracticalTransport streak" in game.log()[start:] and fail("standing up after a rest told the time without falling, as if it were a fall")
    game.put_away("PogoStick"); game.take("PogoStick")
    start = len(game.log()); game.bot("smokefall"); time.sleep(6)
    "ImpracticalTransport streak" in game.log()[start:] and fail("a fall on foot told the time of an earlier ride")

def check_fence_fall():
    """Tripping over a fence is a fall that the engine shows only as a get-up: it tells the time without falling all the same."""
    import shoot
    with game.riding("RollerSkates"):
        game.walk(14); time.sleep(13); game.stop(); game.teleport("low_fence"); shoot.raise_window(); game.bot("smoketrip"); start = len(game.log())
        with game.keys(game.W, game.A, game.RUN): time.sleep(4)
        time.sleep(5); expect_log(start, "ImpracticalTransport streak", "a fall over a fence did not tell the time without falling"); game.teleport("dirt_field")

def check_dropped():
    """The ride is gone in the middle of a fall: the fall goes on, it does not start again as the game's own."""
    game.give("Unicycle"); game.ride("Unicycle"); game.bot("smokenode", 900); start = len(game.log())
    game.bot("smokestumble"); time.sleep(0.4); game.take("Unicycle"); time.sleep(5)
    expect_log(start, "getup_uni/", "losing the ride in a fall broke the fall off"); game.nothing_left()

def check_let_go():
    """A held ride cannot fight. With a zombie near, a rider who tries lets go of it, and so does one who is bitten: it lies beside them and the hands are free."""
    def shove():
        with game.keys(game.SHOVE): time.sleep(0.3)
    def aim():
        with game.aiming(): time.sleep(0.6)
    def held(): return "name=-" not in game.bot("smokewhere")
    for item in ("PogoStick", "Tricycle", "Unicycle"):
        with game.riding(item):
            aim(); shove(); time.sleep(0.5); held() or fail(f"a rider with nobody near let go of the {item}")
            for name, act in (("aims", aim), ("shoves", shove), ("is bitten", lambda: game.bot("smokehit"))):
                game.bot("smokethreat", 0 if name == "is bitten" else 1); time.sleep(0.4); act(); time.sleep(0.5); game.bot("smokethreat", 0)
                held() and fail(f"a rider who {name} keeps the {item} in the hands and cannot fight back"); time.sleep(2)
                grabbed = game.bot("smokegrab"); time.sleep(3)
                grabbed == "grabbed 1" or fail(f"the {item} is not on the ground once after the rider {name}: {grabbed}")
                game.ride(item)

def check_bounces():
    """The mod logs a landing per 0.8 s hop (the sound itself is an anim event and cannot be counted without ears)."""
    with game.riding("PogoStick"):
        game.walk(12); time.sleep(1.5); start = len(game.log()); time.sleep(6.4); hops = game.log()[start:].count("ImpracticalTransport noise"); game.stop()
    print(f"pogo landings in 6.4 s: {hops} (expected 8)")
    6 <= hops <= 10 or fail("the pogo does not land once per hop")

def check_sounds():
    """How often a ride sounds. The skates roll on while they glide, and no two steps sound on top of each other."""
    game.bot("smokehear")
    def heard(item, seconds):
        with game.riding(item):
            game.walk(14); time.sleep(2); start = len(game.log()); time.sleep(seconds); game.bot("stop"); time.sleep(2)
        return [(int(ms), coast == "true") for ms, coast in re.findall(r"HEAR (\d+) coast=(\w+)", game.log()[start:])]
    before = game.log().count("PLAYED"); squeaks = len(heard("Tricycle", 8)); print(f"tricycle squeaks due in 8 s: {squeaks} (expected 10)")
    played = game.log().count("PLAYED") - before; print(f"played, the start included: {played} (expected about 6)")
    3 <= played <= 9 or fail("not about half of the squeaks sound")
    8 <= squeaks <= 12 or fail("the tricycle does not squeak once per turn of the pedals")
    for _ in range(3):
        steps = heard("RollerSkates", 3); any(coast for _, coast in steps) or fail("the skates are silent while they glide")
        len(steps) > 1 and min(b - a for (a, _), (b, _) in zip(steps, steps[1:])) >= 190 or fail("two steps of the skates sound on top of each other")
    for item in ("Stilts", "Tricycle"):
        with game.riding(item):
            game.walk(16); time.sleep(2); start = len(game.log())
            for ground in ("sand", "road_") * 4: game.bot("smokeground", ground); time.sleep(1.8)
            game.bot("smokeground", "off"); game.stop(); taps = [int(ms) for ms in re.findall(r"HEAR (\d+)", game.log()[start:])]
        gaps = [b - a for a, b in zip(taps, taps[1:])]; print(f"{item}, on changing ground: {len(taps)} steps, {min(gaps, default=0)} to {max(gaps, default=0)} ms apart")
        len(taps) > 10 and min(gaps) >= 440 or fail(f"the {item} sounds twice when the ground changes")
    with game.riding("Tricycle"):
        start = len(game.log()); game.bot("smokehonk"); time.sleep(1); honks = game.log()[start:].count("PLAYED"); game.bot("smokeset", "TrikeHorn"); time.sleep(1); after = game.log()[start:].count("PLAYED")
        (honks, after) == (1, 1) or fail(f"the horn sounds {honks} times for one honk, and {after} once the rider is somebody new")
        # neutral is a house's floor, but outdoors nothing echoes
        for ground, floor in (("sand", "Soft"), ("floor_carpet", "Carpet"), ("floors_interior_carpet", "Carpet"), ("road_", ""), ("neutral", "")):
            game.bot("smokeground", ground); game.walk(5); time.sleep(1); start = len(game.log()); time.sleep(4); floors = set(re.findall(r"PLAYED (\w*)", game.log()[start:])); game.stop()
            floors == {floor} or fail(f"on {ground} the tricycle sounds like {floors}, not {floor or 'the street'}")
        for ground, floor in (("off", "Carpet"), ("neutral", "Smooth")):
            game.teleport("carpet"); game.bot("smokeground", ground); game.walk(8); time.sleep(1); start = len(game.log()); time.sleep(4); floors = set(re.findall(r"PLAYED (\w*)", game.log()[start:])); game.stop()
            floors == {floor} or fail(f"in a house (ground {ground}) the tricycle sounds like {floors}, not {floor}")
        game.bot("smokeground", "off")
    game.teleport("dirt_field")
    for sound in ("PogoBounce", "TrikeSqueak", "UniCreak", "SkateRoll", "StiltClonk"):
        for floor in ("", "Smooth", "Soft", "Carpet"):
            said = str(game.bot("smokesound", f"ImpracticalTransport{sound}{floor}")); "known=true" in said or fail(f"a sound is missing: {said}")

def check_swap():
    """Equipping one transport over another: nothing of the first may keep playing."""
    game.give("PogoStick"); game.give("Tricycle"); game.ride("PogoStick"); game.bot("smokenode", 600); start = len(game.log())
    game.bot("smokeequipaction", "Tricycle"); game.ride("Tricycle"); time.sleep(2)      # twice, like an impatient player
    nodes = re.findall(r"NODE \d+ t=\d+ (\S+?)\.?\s", game.log()[start:]); print("swap:", " ".join(nodes))
    nodes and nodes[-1] == "idle_trike/Bob_TrikeIdle" or fail("the tricycle's own idle does not play after swapping it in for the pogo stick")
    any(node.startswith("dismount_pogo") for node in nodes) and not any("+EquipItem" in node for node in nodes) or fail("the rider does not step off the pogo stick first: the arms swing it over the head")
    began = {node: int(t) for t, node in reversed(re.findall(r"NODE \d+ t=(\d+) (\S+?)/", game.log()[start:]))}; off = (began.get("mount_trike", 0) - began["dismount_pogo"]) / 1000
    0.7 < off < 1.9 or fail(f"from stepping off the pogo stick to getting on the tricycle took {off:.1f} s instead of 1.2")
    game.bot("smokestow", "PogoStick"); time.sleep(5); game.bot("smokenode", 1200); game.bot("smokearms"); start = len(game.log()); game.bot("smokemenu", "PogoStick"); time.sleep(11); nodes = re.findall(r"NODE \d+ t=\d+ (\S+?)\.?\s", game.log()[start:])
    print("swap from the bag:", " ".join(nodes)); nodes and nodes[-1].startswith("idle_pogo") or fail("the pogo stick taken out of the bag is not ridden")
    any(node.startswith("dismount_") for node in nodes) and fail("a dismount clip plays in the air while the rider digs in the bag")
    for action in ("ISInventoryTransferAction", "ISEquipWeaponAction"): expect_log(start, f"ARMS {action} hidden", "the arms of an action swing the ride round the rider")
    game.chat(f'/additem "{game.USER}" Base.PillsVitamins'); time.sleep(2); start = len(game.log()); game.bot("smokepill", "PillsVitamins"); time.sleep(5); arms = re.findall(r"ARMS ISTakePillAction (\w+)", game.log()[start:]); game.chat("/removeitem Base.PillsVitamins 0")
    arms == ["show"] or fail(f"taking a pill on a ride: the hands should show the pills once, and nothing else: {arms}")
    things = ("Base.Pencil", "Base.Eraser", "Base.Spoon")
    for thing in things: game.chat(f'/additem "{game.USER}" {thing}'); time.sleep(1)
    start = len(game.log())
    for _ in ("in", "out"): game.bot("smokestow", *things); time.sleep(6)      # and out again: /removeitem does not reach into a bag
    hidden = game.log()[start:].count("ARMS ISInventoryTransferAction hidden")
    for thing in things: game.chat(f"/removeitem {thing} 0"); time.sleep(1)
    hidden == 6 or fail(f"three things moved in one go, twice: the ride is hidden for {hidden} of the 6")
    game.bot("smokesight"); game.chat(f'/additem "{game.USER}" Base.Spoon'); time.sleep(1)
    for prop, right in ((), ["hidden", "show", "hidden"]), (("Base.Spoon",), ["hidden", "show"]):      # with something of its own in hand the action keeps that
        start = len(game.log()); game.bot("smokefiddle", 9, *prop); time.sleep(1); game.bot("smokestumble"); time.sleep(13); log = game.log()[start:]
        arms, sight = re.findall(r"ARMS SmokeFiddle (\w+)", log), re.findall(r"SIGHT \d+ (\w+)", log)
        arms == right and sight[-1:] == ["false"] or fail(f"a fall in the middle of an action {prop}: the hands should go {right} and the ride be in sight at the end: {arms} {sight}")
    start = len(game.log()); game.bot("smokefiddle", 2, "Base.Spoon"); time.sleep(6); log = game.log()[start:]
    re.findall(r"OVER (\w+)", log) == ["true"] and re.findall(r"SIGHT \d+ (\w+)", log)[-1:] == ["false"] or fail("after an action with an item of its own the ride is in the hand for one picture, or stays out of sight")
    start = len(game.log()); game.bot("smokefiddle", 2, "Base.Spoon"); game.bot("smokefloor", "Spoon"); time.sleep(6)      # another action right behind it
    re.findall(r"OVER (\w+)", game.log()[start:]) == ["true"] or fail("between two actions the ride is in the hand for one picture")
    game.bot("smokefloor"); time.sleep(3)
    sight = lambda start: re.findall(r"SIGHT \d+ (\w+)", game.log()[start:])
    start = len(game.log()); game.bot("smokeequipaction", "Spoon"); time.sleep(0.5); game.bot("smokecancel"); time.sleep(4)
    "true" not in sight(start) or fail(f"a swap cancelled on the way off the ride makes it blink: {sight(start)}")
    game.chat("/removeitem Base.Spoon 0"); time.sleep(1)
    game.put_away("PogoStick"); start = len(game.log()); game.ride("PogoStick")
    sight(start) == ["true", "false"] or fail(f"the ride flashes in the hand before the rider mounts (hidden once, then in sight): {sight(start)}")
    game.put_away("PogoStick"); game.take("PogoStick"); game.take("Tricycle"); game.nothing_left()

def check_skates(walking):
    with game.riding("RollerSkates"):
        dirt = ride_speed("RollerSkates", walking, 0.97)
        game.server("heal", game.USER); time.sleep(2)
        game.bot("smokenode", 900); start = len(game.log()); game.walk(-12); time.sleep(4); game.stop(); time.sleep(1)
        expect_log(start, "coast_skates_run/Bob_SkateCoastRun", "the skates do not glide on after stopping")      # the engine calls a bot's walk a run
        game.bot("smokeground", "neutral"); start = len(game.log()); game.walk(12); time.sleep(4); game.bot("stop"); time.sleep(0.5); game.bot("smokeground", "road_"); time.sleep(2)
        glides = [float(d) for d in re.findall(r"coast distance (\S+) tiles", game.log()[start:])]
        "coast distance" not in game.log()[start:].split("forced to road_")[0] or fail("the test changed the ground only after the glide")
        glides and glides[-1] < 1 or fail(f"a glide that comes from slow onto fast ground speeds up again: {glides} tiles")
        game.bot("smokeground", "sand"); stuck = len(game.log()); ride_speed("RollerSkates", walking, 0.3); game.bot("smokeground", "off")
        expect_log(stuck, "clip=Bob_SkateGlideS", "the skater does not struggle on sand")
        game.bot("smokenode", 3000)
        with game.aiming():
            stood = game.bot("smokewhere")
            with game.keys(0x1F): time.sleep(1); rolled = game.bot("smokewhere")      # S
        "Node: aim_skates" in stood and "Node: strafe_skates" in rolled or fail(f"aiming on skates, the rider walks as in shoes: {stood} / {rolled}")
        time.sleep(2); game.bot("smokemask") != "skates" or fail("the legs keep the small steps of the aim")
        sneaks("skates")
        game.teleport("parking_lot"); game.bot("smokecars", 40, "remove"); time.sleep(6)      # parked cars block the walk
        paved = max(game.cruise(20) for _ in range(3))      # best of three: something can still be in the way
        print(f"RollerSkates on pavement: {paved:.2f} tiles/s")
        paved > dirt * 1.5 or fail("skates are not clearly faster on pavement than on dirt")
        game.teleport("dirt_field")

def check_speed_setting(walking):
    """The sandbox setting, on a slow ride and on skates on pavement, which are fast already; and the legs get sore."""
    stiff = lambda: float(game.server("lua", "return getOnlinePlayers():get(0):getBodyDamage():getBodyPart(BodyPartType.LowerLeg_L):getStiffness()")["msg"])
    for item, ground in (("PogoStick", "neutral"), ("RollerSkates", "road_")):
        with game.riding(item):
            game.bot("smokeground", ground); before, seen = stiff(), {}
            try:
                for setting in (1, 2, 3, 4):
                    game.bot("smokespeed", setting); game.server("heal", game.USER); time.sleep(2)
                    seen[setting] = max(game.cruise(17), game.cruise(-17)); want = game.expected()[0]      # long enough for the fast one
                    abs(seen[setting] - want) <= 0.3 * want or fail(f"{item} at speed setting {setting}: {seen[setting]:.2f} tiles/s, the mod expects {want:.2f}")
            finally:
                game.bot("smokespeed", 1); game.bot("smokeground", "off")
            sore = stiff() - before
        print(f"{item} by speed setting:", " ".join(f"{v:.2f}" for v in seen.values()), f"walking {walking:.2f}, legs {sore:+.2f}")
        seen[2] < seen[1] and 0.8 * walking < seen[3] < 1.25 * walking and seen[3] < seen[4] < 1.7 * walking or fail(f"{item}: the speed settings do not mean what they say")
        sore > 0 or fail(f"{item} does not make the legs sore")
    with game.riding("RollerSkates"):      # worn out, pavement gives no bonus: the setting must not count one
        game.bot("smokeground", "road_"); game.bot("smokespeed", 3); game.bot("smokehold", 0.02); time.sleep(2)
        start = len(game.log()); game.cruise(12); game.bot("smokehold"); game.bot("smokespeed", 1); game.bot("smokeground", "off")
        spent = [float(v) for tier, v in re.findall(r" pace .*tier=(\d) expected=([\d.]+\d)", game.log()[start:]) if tier != "3"]      # the server gives the endurance back for a moment now and then
        print("worn out on pavement at walking speed: expects", spent)
        spent and min(spent) > 0.8 * walking or fail(f"a worn-out skater on pavement goes at {spent} tiles/s at the setting for walking speed")
    with game.riding("PogoStick"):
        game.server("heal", game.USER); game.bot("smokeground", "neutral"); free = max(game.cruise(12), game.cruise(-12))
        for _ in range(2): game.chat(f'/additem "{game.USER}" Base.Sledgehammer'); time.sleep(2)
        time.sleep(4); loaded = max(game.cruise(12), game.cruise(-12)); game.chat("/removeitem Base.Sledgehammer 0"); game.bot("smokeground", "off")
        print(f"PogoStick: {free:.2f} tiles/s, {loaded:.2f} with a heavy load"); loaded < 0.97 * free or fail("a heavy load does not slow a ride")

def check_extras():
    """What hangs on parts of the game that are likely to move: the horn, getting into a car, the fall rate, and what a rider may not do."""
    with game.riding("Tricycle"): game.bot("smokehonk")
    game.give("Stilts"); (tried := game.bot("smokebreak", "Stilts")) == "queued 0" or fail(f"broken stilts can be put on: {tried}"); game.take("Stilts")
    game.teleport("carpet"); game.bot("tp", 7919.5, 11458.5); time.sleep(3)      # chairs round a table
    with game.riding("PogoStick"):
        game.chat(f'/additem "{game.USER}" Base.Book'); game.bot("smokesight"); game.bot("smokearms"); start = len(game.log()); game.bot("smokemove", "seat"); time.sleep(12); sat = game.bot("smokewhere")
        "state=sitonfurniture" in sat or fail(f"the test could not make the rider sit on a chair: {sat}")
        re.findall(r"SIGHT \d+ (\w+)", game.log()[start:])[-1:] == ["true"] or fail("on a chair the pogo stick hangs in the hand")
        start = len(game.log()); game.bot("smokeuse", "read", "Base.Book"); time.sleep(4); arms = re.findall(r"ARMS ISReadABook (.*)", game.log()[start:])
        arms and all(shown.startswith("show nil ") for shown in arms) and "state=sitonfurniture" in game.bot("smokewhere") or fail(f"reading on a chair brings the pogo stick back into the hand: {arms}")
        game.bot("smokenode", 600); start = len(game.log()); game.walk(1); time.sleep(6); game.stop(); game.chat("/removeitem Base.Book 0"); up = game.log()[start:]
        "mount_pogo/" in up and re.findall(r"SIGHT \d+ (\w+)", up)[-1:] == ["false"] or fail("after the chair the rider does not get back on the pogo stick")
        game.bot("smokenode", 600); start = len(game.log()); game.bot("smokemove", "seat"); time.sleep(6); down = game.log()[start:]      # from beside it the last step is a side-step
        "strafe" in down or fail("the test did not make the rider side-step to the chair")
        re.search(r"SIGHT \d+ true strafe", down) or fail("on the side-step to a chair the pogo stick hangs in the hand")
        game.walk(1); time.sleep(6); game.stop()
    with game.riding("Stilts"):
        game.bot("smokenode", 600); start = len(game.log()); game.bot("smokemove", "seat"); time.sleep(6); down = game.log()[start:]
        "strafeDefault" in down or fail("the test did not make the rider on stilts side-step to the chair")
        "+StrafeStilts" in down or fail("on the side-step to a chair the rider on stilts stands on the ground")
        game.walk(1); time.sleep(7); game.stop()
    game.teleport("parking_lot"); game.bot("smokecars", 40, "remove"); time.sleep(3)
    with game.riding("Stilts"):
        (tried := game.bot("smokesquats")) == "queued 0" and "Node: idle_stilts" in game.bot("smokewhere") or fail(f"a rider does squats on stilts: {tried}")
        game.chat(f'/additem "{game.USER}" Base.BaseballBat'); time.sleep(3); game.bot("smokeequipaction", "BaseballBat"); time.sleep(4)
        (tried := game.bot("smokesquats", "window")) == "queued 0" or fail(f"the exercise window undresses a rider on stilts for squats that are refused: {tried}")
        tried = game.bot("smokedrag"); time.sleep(3); hands = game.server("lua", "return tostring(getOnlinePlayers():get(0):getPrimaryHandItem())")["msg"]; game.chat("/removeitem Base.BaseballBat 0"); time.sleep(2)
        tried == "queued 0" and "BaseballBat" in hands or fail(f"a rider on stilts who may not drag a body is left with empty hands: {tried}, {hands}")
        at = game.pos(); made = game.server("lua", f"return tostring(addVehicleDebug('Base.CarNormal', IsoDirections.N, nil, getSquare({int(at['x']) + 2}, {int(at['y'])}, 0)))")["msg"]; time.sleep(4)
        for rate, falls in ((1, True), (0, False)):
            game.bot("smokeoption", "fallRate", rate); start = len(game.log()); game.bot("smokecar"); time.sleep(6); fell = "ImpracticalTransport stumble" in game.log()[start:]
            fell or game.bot("smokecar", 1); time.sleep(6)
            fell == falls or fail(f"getting into a car on stilts at fall rate {rate}: {'a' if fell else 'no'} fall ({made})")
        game.bot("smokeoption", "fallRate", 1)
    game.bot("smokecars", 40, "remove"); time.sleep(3); game.teleport("dirt_field")

def check_hazards():
    """Stairs, a shove, a swing and rain on skates. The chances are set to 1: what is tested is that the mod notices."""
    import shoot
    with game.riding("RollerSkates"):
        was = {"stairFall": 0.6, "fightFall": 0.15}      # as in the Lua's profile
        for chance in was: game.bot("smokeprofile", chance, 1)
        def press(seconds, *keys):
            with game.keys(*keys): time.sleep(seconds)
        steady = {"stumble": 1, "stopFall.walk": 1, "stopFall.run": 1}; before = {name: float(game.bot("smokeprofile", name).split("=")[1]) for name in steady}
        for chance, share in steady.items(): game.bot("smokeprofile", chance, share)
        game.bot("smokecalm", 0); start = len(game.log())
        with game.aiming():
            for _ in range(5): press(0.8, 0x1F); time.sleep(0.6)      # S
        "ImpracticalTransport stumble" in game.log()[start:] and fail("a skater who only aims and steps about falls for no reason they can see")
        time.sleep(1); press(3, game.W); time.sleep(5); expect_log(start, "ImpracticalTransport stumble", "the test cannot tell: with these chances a skater who does not aim has to fall")
        game.bot("smokecalm", 1)
        for chance, share in before.items(): game.bot("smokeprofile", chance, share)
        def causes(what, noticed, act):
            shoot.raise_window(); start = len(game.log()); act(); time.sleep(4)
            expect_log(start, f"ImpracticalTransport {noticed}", f"skates: the mod did not notice a {what}"); expect_log(start, "ImpracticalTransport stumble", f"skates: no fall after a {what}")
        causes("shove", "fought", lambda: press(0.3, game.SHOVE))
        game.chat(f'/additem "{game.USER}" Base.BaseballBat'); time.sleep(3); game.bot("smokeequipaction", "BaseballBat"); time.sleep(3)
        causes("swing", "fought", game.swing)
        game.bot("smokeunequipaction"); time.sleep(3); game.chat("/removeitem Base.BaseballBat 0")
        game.teleport("stairs"); causes("flight of stairs", "stairs", lambda: press(4, game.W, game.D))
        game.teleport("parking_lot"); risk = {}
        for sky, command in (("dry", "/stopweather"), ("rain", "/startrain 100")):
            game.chat(command); time.sleep(8); game.cruise(12); risk[sky] = float(game.expected()[1]["risk"])
        game.chat("/stopweather"); print("risk of falling on pavement:", risk)
        for chance, share in was.items(): game.bot("smokeprofile", chance, share)
        risk["rain"] > risk["dry"] * 2 or fail("rain does not make skating riskier")
        game.teleport("dirt_field")

def check_one_ride():
    """A ride for the hands and one for the feet do not go together, whichever comes first."""
    for first, second in (("Stilts", "PogoStick"), ("Tricycle", "RollerSkates")):
        game.give(second)
        game.give(first); game.ride(first); game.bot("smokenode", 600); start = len(game.log()); game.ride(second)
        if first == "Stilts": game.bot("smokemenu", second); time.sleep(5)      # the menu's equip is another way in
        "mount_" in "".join(re.findall(r"NODE \d+ t=\d+ (\S+)", game.log()[start:])) and fail(f"{first} is mounted again after {second} was refused")
        held, worn = "." in game.pos()["weapon"], game.bot("smokeworn")
        (held, worn) == (first == "Tricycle", "Stilts" if first == "Stilts" else "") or fail(f"{second} taken while on {first}: held {held}, worn {worn!r}")
        game.put_away(first); game.ride(second)
        (game.pos()["weapon"] or game.bot("smokeworn")).endswith(second) or fail(f"{second} is still refused after {first} was put away")
        game.put_away(second); game.take(first); game.take(second)
    game.nothing_left()

def climb_ms(log, clip="mount_stilts"):
    """How long each climb onto the stilts in this piece of the client log lasted."""
    times = [(node, int(t)) for t, node in re.findall(r"NODE \d+ t=(\d+) (\S+?)/", log)]
    return [after - t for (node, t), (_, after) in zip(times, times[1:]) if node == clip]

def check_stilts(walking):
    """Up from the ground, walk, and down again to the ground, the way a player puts them on and takes them off."""
    game.bot("smokenode", 12000); start = len(game.log())
    with game.riding("Stilts"):
        expect_log(start, "mount_stilts/Bob_StiltsMount", "nobody clambered up on the stilts")
        game.put_away("Stilts"); start = len(game.log()); game.bot("smokewear", "Stilts"); time.sleep(3); game.bot("smokebusy", 1); time.sleep(6); climb = game.log()[start:]
        up = climb_ms(climb)
        "SMOKEBUSY done" in climb and up and max(up) > 2500 or fail(f"something ordered on the way up on the stilts does not wait for it, the rider jumps to full height: {up} ms")
        game.put_away("Stilts"); game.chat(f'/additem "{game.USER}" Base.Hammer'); time.sleep(2); start = len(game.log()); game.bot("smokewear", "Stilts"); game.bot("smokeequipaction", "Hammer"); time.sleep(9); climb = game.log()[start:]
        "+EquipItem" not in climb[climb.find("mount_stilts/"):].split("idle_stilts/")[0] or fail("something queued behind putting the stilts on runs during the climb: the rider jumps to full height")
        "mount_stilts/" in climb or fail("something queued behind putting the stilts on: nobody clambered up")
        game.bot("smokeunequipaction"); time.sleep(3); game.chat("/removeitem Base.Hammer 0"); time.sleep(1)
        for order in (0, "then"):
            game.bot("smokesit", 1); time.sleep(4); start = len(game.log()); game.bot("smokesit", order); game.bot("smokebusy", 1); time.sleep(9); climb = game.log()[start:]
            "climb_stilts/" in climb and "idle_stilts/" not in climb.split("climb_stilts/")[0] or fail(f"after sitting on the ground on stilts nobody clambers up ({order}): the rider jumps to full height")
            up = climb_ms(climb, "climb_stilts"); "SMOKEBUSY done" in climb and up and max(up) > 2500 or fail(f"something ordered while getting up from the ground on stilts does not wait for the climb ({order}): {up} ms")
        ride_speed("Stilts", walking, 0.7); sneaks("stilts")
        time.sleep(1); game.bot("smokemask") == "stilts" or fail("the legs are not held up before the aim: the rider dips when it starts")
        game.bot("smokeface", 0, 5); time.sleep(2); game.bot("smokeface", 0, -5); time.sleep(0.2); turned = game.bot("smokewhere"); time.sleep(2)
        "Node: turn_stilts" in turned and "aim_stilts" not in turned or fail(f"turning on the spot on stilts plays no turning clip, or the legs stand still in it: {turned}")
        game.chat(f'/additem "{game.USER}" Base.Shotgun'); time.sleep(2); game.bot("smokeequipaction", "Shotgun"); time.sleep(0.4); drawn = game.bot("smokewhere"); time.sleep(4)
        "Node: EquipItem" in drawn and "Node: aim_stilts" in drawn or fail(f"taking a gun in hand puts the rider on the ground: {drawn}")
        with game.aiming(): game.bot("smokerack"); time.sleep(0.3); racked = game.bot("smokewhere")
        "Rack" in racked and "Node: aim_stilts" in racked or fail(f"racking a shotgun puts the rider on the ground: {racked}")
        game.bot("smokeunequipaction"); time.sleep(4); game.chat("/removeitem Base.Shotgun 0"); time.sleep(1)
        game.chat(f'/additem "{game.USER}" Base.Hammer'); time.sleep(2); start = len(game.log()); game.bot("smokefloor", "Hammer"); time.sleep(3); dropped = game.log()[start:]
        "LootLow" not in dropped or fail("dropping something makes the rider bob down from the stilts")
        game.bot("smokefloor"); time.sleep(0.4); low = game.bot("smokewhere"); time.sleep(4)
        "Node: LootLow" in low and "aim_stilts" not in low or fail(f"picking something up from the ground does not step off the stilts: {low}")
        game.bot("smokeset", "LootPosition", "Low"); game.bot("smokestow", "Hammer"); time.sleep(0.8); stowed = game.bot("smokewhere"); time.sleep(4); game.bot("smokeset", "LootPosition"); game.bot("smokestow", "Hammer"); time.sleep(5)
        "Node: TransferItemOnSelf" in stowed and "Node: aim_stilts" in stowed or fail(f"moving something into the bag puts the rider on the ground: {stowed}")
        game.chat("/removeitem Base.Hammer 0"); time.sleep(1)
        game.bot("smokefiddle", 2, "none", "ISInventoryTransferAction"); time.sleep(0.6); looting = game.bot("smokewhere"); time.sleep(3)
        game.bot("smokefiddle", 2, "none", "ISInventoryTransferAction"); game.bot("smokeset", "LootPosition", "High"); time.sleep(0.6); high = game.bot("smokewhere"); time.sleep(3); game.bot("smokeset", "LootPosition")
        "Node: loothigh_stilts" in high or fail(f"looting a high shelf puts the rider on the ground: {high}")
        "Node: loot_stilts" in looting and "Node: aim_stilts" in looting or fail(f"looting at standing height puts the rider on the ground: {looting}")
        game.chat(f'/additem "{game.USER}" Base.Trousers_Black'); time.sleep(2); game.bot("smokewear", "Trousers_Black"); time.sleep(0.8); dressed = game.bot("smokewhere"); time.sleep(4)
        "Node: WearClothingLegs" in dressed and "aim_stilts" not in dressed or fail(f"putting trousers on does not step off the stilts: {dressed}")
        game.chat("/removeitem Base.Trousers_Black 0"); time.sleep(1); game.dress()
        game.chat(f'/additem "{game.USER}" Base.PaintRed'); time.sleep(2); game.bot("smokeequipaction", "PaintRed", "left"); time.sleep(4); bucket = game.bot("smokemask"); game.bot("smokeunequipaction"); time.sleep(3); game.chat("/removeitem Base.PaintRed 0"); time.sleep(1)
        bucket not in ("", "stilts") or fail("the arm does not hold a paint can on stilts")
        game.chat(f'/additem "{game.USER}" Base.HandTorch'); time.sleep(2); game.bot("smokeequipaction", "HandTorch", "left"); time.sleep(4); torch = game.bot("smokemask")
        torch not in ("", "stilts") or fail("the arm does not hold a torch on stilts")
        with game.aiming():
            aimed = game.bot("smokewhere")
            with game.keys(0x1F): time.sleep(1); walked = game.bot("smokewhere")      # S
        time.sleep(1.5); after = game.bot("smokemask"); game.bot("smokeunequipaction"); time.sleep(4); empty = game.bot("smokemask")
        game.chat(f'/additem "{game.USER}" Base.BaseballBat'); time.sleep(2); game.bot("smokeequipaction", "HandTorch", "left"); time.sleep(4); game.bot("smokeequipaction", "BaseballBat"); time.sleep(4); swapped = game.bot("smokemask")
        game.bot("smokeunequipaction"); time.sleep(4); game.chat("/removeitem Base.HandTorch 0"); time.sleep(1); game.chat("/removeitem Base.BaseballBat 0"); time.sleep(1)
        "Node: aim_stilts" in aimed and "Node: strafe_stilts" in walked or fail(f"aiming on stilts puts the rider on the ground: {aimed} / {walked}")
        after == torch or fail(f"after aiming on stilts the arm does not hold the torch again: {after!r}")
        empty == "stilts" and "Torch" not in swapped or fail(f"the arm still holds the torch that was put away: {empty!r}, or swapped for a bat: {swapped!r}")
        start = len(game.log()); game.bot("smokestumble"); time.sleep(8); expect_log(start, "fall_stilts/Bob_FallLanding_HeavyFall", "the stilts' fall clip never played")
        expect_log(start, "clamber_stilts/Bob_StiltsMount", "after a fall the rider floats up to the height of the stilts instead of clambering")
        start = len(game.log()); game.bot("smokestumble"); time.sleep(3); game.bot("smokebusy", 1); time.sleep(9); fallen = game.log()[start:]
        "NODE" in fallen[fallen.rfind("clamber_stilts/"):fallen.find("SMOKEBUSY done")] or fail("something ordered in a fall does not wait until the rider has clambered up")
        "SMOKEBUSY done" in fallen and "clamber_stilts/" in fallen and "onfront/" not in fallen or fail("an action while the rider clambers up throws them back to the ground")
        game.chat(f'/additem "{game.USER}" Base.Shoes_Black'); start = len(game.log()); game.bot("smokestumble"); time.sleep(3); game.bot("smokewear", "Shoes_Black"); time.sleep(12); shod = game.log()[start:]
        "clamber_stilts/" in shod and "onfront/" not in shod or fail("other shoes put on while the rider clambers up throw them back to the ground")
        game.chat("/removeitem Base.Shoes_Black 0"); game.ride("Stilts")
        start = len(game.log()); game.bot("smokestumble"); time.sleep(1.5); game.bot("smokeunwear", "Stilts"); time.sleep(11); taken = game.log()[start:]
        order = [taken.find(node + "/") for node in ("clamber_stilts", "dismount_stilts", "getup_stilts")]
        -1 < order[0] < order[1] < order[2] and "onfront/" not in taken or fail("stilts taken off right after a fall: the rider does not get up first and then step off")
        game.ride("Stilts"); time.sleep(2); start = len(game.log()); at = game.pos(); game.bot("tp", at["x"], at["y"], 2); time.sleep(9)
        expect_log(start, "clamber_stilts/Bob_StiltsMount", "after a drop the rider floats up to the height of the stilts instead of clambering")
        start = len(game.log())
    began = {node: int(t) for t, node in reversed(re.findall(r"NODE \d+ t=(\d+) (\S+?)/", game.log()[start:]))}      # when each node first played
    down = (began.get("getup_stilts", 0) - began.get("dismount_stilts", 0)) / 1000; print(f"off the stilts in {down:.1f} s, then up from the ground")
    1.9 < down < 4 or fail("getting off the stilts was cut short, or did not go down to the ground and up again")

def check_push():
    """Both sides of a pushed tricycle play their clips, and the rider rolls without a key. One player cannot show who pushes whom: that needs two.
    Needs a client that no second player has pushed: the mod repeats the variables it once set, over the ones set here."""
    speeds = {}      # every log line ends in a full stop: with it, a clip's name is the whole name
    game.teleport("dirt_field")
    with game.riding("Tricycle"):
        game.bot("smokenode", 6000); game.bot("smokehear")
        for gait, clip in (("walk", "Bob_TrikePushed"), ("Run", "Bob_TrikePushedRun")):
            start = len(game.log()); game.bot("smokeset", "TrikePushed", gait); time.sleep(1); speeds[gait] = game.speed(3); game.bot("smokeset", "TrikePushed")
            expect_log(start, f"pushed_trike_{gait.lower()}/{clip}.", f"the rider's clip for a {gait} push never played")
            2 <= game.log()[start:].count("HEAR ") or fail("a pushed tricycle does not squeak")
    print(f"pushed tricycle: walk {speeds['walk']:.2f}, run {speeds['Run']:.2f} tiles/s")
    1.2 < speeds["walk"] < speeds["Run"] * 0.9 or fail("a pushed tricycle does not roll as fast as its friend walks and runs")
    game.teleport("dirt_field"); game.bot("smokenode", 6000)
    for push, clip in (("heave", "Bob_TrikeHeave"), ("walk", "Bob_TrikePush"), ("Run", "Bob_TrikePushRun")):
        start = len(game.log()); game.bot("smokeset", "TrikePushing", push); game.walk(6); time.sleep(3); game.stop()
        expect_log(start, f"push_trike_{push.lower()}/{clip}.", f"the friend's {push} clip never played")
    game.bot("smokeset", "TrikePushing"); start = len(game.log()); game.bot("smokeset", "TrikeLetGo", "true"); game.walk(3); time.sleep(2); game.stop(); game.bot("smokeset", "TrikeLetGo", "false")
    expect_log(start, "let_go_trike/Bob_Idle.", "a friend who lets go does not stand still")

def check_pick_up():
    """The interact key on a held ride lays it down, and next to one on the ground takes it up and gets on, once per press; also with the UI hidden."""
    game.teleport("dirt_field")
    for item, name in (("PogoStick", "Pogo"), ("Tricycle", "Trike"), ("Unicycle", "Uni")):
        low = name.lower(); game.give(item); game.ride(item); game.bot("smokenode", 6000); start = len(game.log())
        with game.keys(game.CLIMB): time.sleep(0.2)
        time.sleep(4); hands, lying = game.bot("smokehands"), game.bot("smokelying"); off = game.log()[start:]
        hands == "hands empty" and lying.startswith(item) or fail(f"the interact key does not lay the {item} down: {hands}, on the ground: {lying}")
        f"dismount_{low}/" in off and (name == "Trike" or f"laydown_{low}/" in off) or fail(f"laying the {item} down plays none of our clips")
        start = len(game.log())
        with game.keys(game.CLIMB): time.sleep(1.2)      # held down it still counts once
        time.sleep(5); rider, lying = game.bot("smokewhere"), game.bot("smokelying"); on = game.log()[start:]
        "name=- " not in rider and lying == "nothing" or fail(f"the interact key does not take the {item} up: {rider}, on the ground: {lying}")
        f"mount_{low}/" in on and (name == "Trike" or f"pickup_{low}/" in on) or fail(f"taking the {item} up plays none of our clips")
        game.bot("smokeface", -1, 0); time.sleep(2); game.bot("smokesit", 1); time.sleep(4); seen = game.bot("smokefacing")      # away from where aiming() points
        with game.aiming(): time.sleep(1); aimed = game.bot("smokefacing")
        game.bot("smokesit", 0); time.sleep(5)
        "sitting=true" in aimed and aimed.split()[0] != seen.split()[0] and "name=- " not in game.bot("smokewhere") or fail(f"sitting with the {item}, aiming does not turn the rider: {seen}, then {aimed}")
        game.bot("smokeview", 0)      # the loot window no longer lists the ground
        for hold, there in ((5, True), (5, False)):      # held for longer than it takes, and the second time on the ground for this item
            with game.keys(game.CLIMB): time.sleep(hold)
            time.sleep(3); lying = game.bot("smokelying")
            (lying != "nothing") == there or fail(f"the interact key held for {hold} s with the {item}, UI hidden: on the ground: {lying}")
        game.bot("smokeui")
        print(f"{item}: laid down and taken up with the interact key"); game.put_away(item); game.take(item); game.nothing_left()
    game.teleport("carpet"); game.give("PogoStick"); game.ride("PogoStick")
    for name, y, dx, dy, height in (("a wall", 11463.5, 0, 1, 0), ("the stairs", 11460.5, -1, 0, 0.22), ("the foot of the stairs", 11460.5, 0, 1, 0)):      # on the rider's own spot where it cannot lie ahead
        x = 7920.5 if name == "a wall" else 7921.5
        name == "the foot of the stairs" or game.bot("tp", int(x), int(y)); time.sleep(4)      # to the tile's corner; walking does the rest
        game.bot("goto", x, y); time.sleep(4); game.stop(); game.bot("smokeface", dx, dy); time.sleep(2)
        with game.keys(game.CLIMB): time.sleep(0.2)
        time.sleep(5); lying = game.bot("smokelying"); spot = re.match(r"PogoStick ([\d.]+),([\d.]+),([\d.]+)", lying)
        own = spot and abs(float(spot[1]) - x) < 0.2 and abs(float(spot[2]) - y) < 0.2
        spot and own == (name != "the foot of the stairs") and abs(float(spot[3]) - height) < 0.08 or fail(f"at {name} the pogo stick does not lie where it can be seen: {lying}")
        with game.keys(game.CLIMB): time.sleep(0.2)
        time.sleep(5.5); game.bot("smokelying") == "nothing" or fail(f"at {name} the pogo stick cannot be taken up again")
    print("laid down at a wall and on stairs: in sight, and taken up again"); game.put_away("PogoStick"); game.take("PogoStick"); game.teleport("dirt_field"); game.nothing_left()

def check_snow():
    """Winter lies on top of the floor, which keeps its name: the mod has to see it there."""
    with game.riding("RollerSkates"), game.snow():
        game.teleport("parking_lot"); here = game.bot("smokesnow", "on")
        "true" in here or fail(f"the test could not make it snow: {here}")
        game.cruise(8); pace = game.expected()[1]
    print("skates on a snowy parking lot:", pace["clip"], "ground", pace["ground"])
    pace["ground"] == "0.55" and pace["clip"] == "Bob_SkateGlideS" or fail("the mod does not see the snow")
    game.teleport("dirt_field")

def check_reading():
    """A book out of the bag stays open while riding, and the endurance a ride costs stays gone, though the server owns it."""
    import shoot
    with game.riding("PogoStick"):
        shoot.raise_window(); game.server("heal", game.USER); game.chat(f'/additem "{game.USER}" Base.Book'); time.sleep(3)
        game.bot("smokestow", "Base.Book"); time.sleep(4); game.bot("smokeuse", "read", "Base.Book"); time.sleep(5)      # out of the bag, as players do
        with game.keys(game.W):
            time.sleep(12); left = float(game.server("lua", "return getOnlinePlayers():get(0):getStats():get(CharacterStat.ENDURANCE)")["msg"])      # still riding: a rest of 3 s makes up for it
        print("endurance after 12 s of riding:", left); now = game.bot("smokewhere")
        "read_pogo" in now or fail(f"riding on ended the reading: {now}")
        left < 1 or fail("the endurance the ride cost came back")
        game.stop(); game.chat("/removeitem Base.Book 0"); time.sleep(1)

def check_stride():
    """On stilts, walking at a low fence is enough to get over it."""
    import shoot
    with game.riding("Stilts"):
        game.teleport("low_fence"); shoot.raise_window()
        with game.keys(game.W, game.A): time.sleep(5)
        time.sleep(1); x = game.pos()["x"]; x < 8017.8 or fail(f"the stilts did not step over the fence (x={x})")
        game.teleport("dirt_field")

def check_window():
    """The game itself hides what is in the hands while a window is opened: the ride must not come back before that is over."""
    game.bot("smokesight"); game.teleport("low_fence"); x, y = map(int, game.bot("smokewindow", "where").split()[:2]); game.bot("tp", x + 0.5, y + 0.5); time.sleep(5)
    game.give("PogoStick"); game.ride("PogoStick")      # not game.riding: the daycare's own tricycle would count as left behind
    for _ in ("open", "close"):
        start = len(game.log()); game.bot("smokewindow"); time.sleep(5)
        sight = re.findall(r"SIGHT \d+ (\w+) (\w+)", game.log()[start:])
        sight and sight[0][0] == "true" and sight[-1][0] == "false" and ("false", "openwindow") not in sight and ("false", "closewindow") not in sight or fail(f"at a window the ride comes back too early, or not at all: {sight}")
    game.put_away("PogoStick"); game.take("PogoStick"); game.teleport("dirt_field"); game.nothing_left()

def check_looks():
    """The server picks a new item's look; the client has the same one for the hand and the icon, and on the ground for the held rides (worn ones: check_repo.py)."""
    for item in ITEMS:
        worn = item in ("RollerSkates", "Stilts"); game.chat(f'/additem "{game.USER}" ImpracticalTransport.{item} 12'); time.sleep(4)
        look = "tostring(i:getVisual():getTextureChoice())" if worn else "i:getWeaponSprite()"
        there = dict(x.split("=") for x in game.server("lua", f"local out, items = {{}}, getOnlinePlayers():get(0):getInventory():getItemsFromType('{item}') for n = 0, items:size() - 1 do local i = items:get(n) table.insert(out, i:getID() .. '=' .. {look}) end return table.concat(out, ' ')")["msg"].split())
        here = dict(x.split("=") for x in game.bot("smokelooks", item).split()); looks = {}
        for number, shown in here.items():
            look, ground, icon = shown.split("/"); letter = ["", "_B", "_C", "_D"][int(look)] if worn else look.removeprefix(f"{item}_3d"); looks[letter or "_A"] = looks.get(letter or "_A", 0) + 1
            (there.get(number), ground, icon) == (look, f"{item}_Ground" if worn else look, item + letter) or fail(f"{item} {number} looks different here and there: the server has {there.get(number)}, the client {shown}")
        print(f"looks of {item}: {looks}"); len(here) >= 12 and len(looks) > 1 or fail(f"twelve new {item}s have {len(looks)} look(s) between {len(here)} of them")
        game.take(item)

def check_placed():
    """The tricycle in the Rosewood daycare lies there once, and its mark comes back from the chunk's file with it: the test server is killed, so whatever is not in that file is lost."""
    square = "local s = getSquare(8002, 11518, 0) if not s then return 'not loaded' end "
    count = square + "local n, objects = 0, s:getWorldObjects() for i = 0, objects:size() - 1 do if objects:get(i):getItem():getFullType() == 'ImpracticalTransport.Tricycle' then n = n + 1 end end return n .. ' marked ' .. tostring(s:getModData().ImpracticalTransportPlaced)"
    seen = []
    for place in ("low_fence", "dirt_field", "low_fence"): game.teleport(place); seen.append(game.server("lua", count)["msg"])
    game.teleport("dirt_field"); print("placed tricycle: at the daycare, away, back:", seen)
    seen == ["1 marked true", "not loaded", "1 marked true"] or fail("the placed tricycle is not there exactly once with its mark, before and after its chunk was unloaded")

DOOR = (7919, 11461)
def make_zombie():
    """The tester dies infected on stilts south of that door, and rises."""
    x, y = DOOR[0] + 0.5, DOOR[1] + 1.5
    game.teleport("carpet"); game.give("Stilts"); game.ride("Stilts"); game.bot("tp", x, y); time.sleep(3); game.bot("smokedoor", *DOOR); game.bot("god", 0)
    game.server("lua", f"local p for i = 0, getOnlinePlayers():size() - 1 do if getOnlinePlayers():get(i):getUsername() == '{game.USER}' then p = getOnlinePlayers():get(i) end end p:setGodMod(false) local b = p:getBodyDamage() b:setInfected(true) b:setInfectionMortalityDuration(0.01) b:setInfectionTime(0) b:setOverallBodyHealth(0) p:setHealth(0)")
    time.sleep(12)
    game.server("lua", f"for dx = -2, 2 do for dy = -2, 2 do local s = getSquare({int(x)} + dx, {int(y)} + dy, 0) local bodies = s and s:getDeadBodys() for i = 0, bodies and bodies:size() - 1 or -1 do bodies:get(i):setReanimateTime(getGameTime():getWorldAgeHours()) end end end")

def check_zombie():
    """A player who dies infected on stilts rises on them, walks tall, falls at a doorway and nowhere else, and clambers up again. The last check: it costs the tester's life."""
    make_zombie(); x, door = DOOR[0] + 0.5, DOOR
    seen = []
    def watch(seconds, *nodes):      # until it has been through these, in this order
        seen.clear(); end, left = time.time() + seconds, list(nodes)
        while left:
            time.time() < end or fail(f"the zombie on stilts never got to {left}; last seen: {seen[-1]}")
            seen.append(game.bot("smokezombie")); left = left[left[0] in seen[-1]:]; time.sleep(0.2)
    watch(30, "ours=1 state=idle nodes=stilts_stand")
    game.bot("smokezombie", door[0], door[1] - 4); watch(30, "state=pathfind nodes=stilts_walk", "stilts_fall_front", "state=onground", "stilts_up", "ours=1 state=idle nodes=stilts_stand")
    game.bot("smokezombie", door[0] - 3, door[1] - 2); watch(20, "stilts_walk", "state=idle nodes=stilts_stand"); any("falldown" in s for s in seen) and fail("a zombie on stilts fell in the open")
    game.bot("smokezombie", "shove"); watch(30, "stilts_fall_back", "state=getup-fromonback nodes=stilts_up", "nodes=stilts_stand")
    print("zombie on stilts:", seen[-1])
    game.bot("smokezombie", "put", x, door[1] - 0.5); time.sleep(1); game.bot("smokezombie", "shove"); watch(30, "stilts_fall_back", "state=getup-fromonback nodes=stilts_up", "nodes=stilts_stand")      # its back to the door
    ways = [float(s.split()[-1]) for s in seen]; print(f"zombie pushed back through the door at {door[1]}: from {ways[0]} to {ways[-1]}")
    ways[0] < door[1] < ways[-1] or fail("the push did not take the zombie on stilts through the doorway: nothing is tested")
    any("stilts_fall_front" in s for s in seen) and fail("a zombie on stilts pushed back through a doorway falls a second time, onto its face")
    for page in (1, 2, 3, 4): game.bot("smokelife", page); time.sleep(3)
    time.sleep(8); game.bot("god", 1); game.server("admin", game.USER); game.teleport("dirt_field")

def check_lost_clip():
    """With --lose, which makes the game's lost-animation bug happen: the ride must go on with another clip."""
    with game.riding("PogoStick"):
        start = len(game.log()); game.bot("smokestumble"); time.sleep(15); expect_log(start, "lost the animation of fall_pogo", "the lost fall clip went unnoticed")
        "state=idle" in game.bot("smokewhere") or fail("the rider still lies there after losing the fall clip")
        start, x = len(game.log()), game.pos()["x"]; game.walk(8); time.sleep(8); game.stop()
        expect_log(start, "lost the animation of walk_pogo", "the lost clip went unnoticed")
        game.pos()["x"] > x + 1 or fail("the rider is still stuck after losing the clip")
    with game.riding("Unicycle"):
        start = len(game.log()); game.bot("smokestumble"); time.sleep(10); expect_log(start, "lost the animation of getup_uni", "the lost get-up clip went unnoticed")
        "state=idle" in game.bot("smokewhere") or fail("the rider still lies there after losing the get-up clip")

def check_sprint_keys():
    """The bot cannot press keys and a gait it forces hides sprint problems, so only this shows that a person's sprint key reaches the sprint clip."""
    import shoot      # here, not at the top: it needs Windows and Pillow, and CI runs the static stage without either
    speeds = {}
    with game.riding("PogoStick"):
        for gait, key in (("Run", game.RUN), ("Sprint", game.SPRINT)):
            shoot.raise_window(); start = len(game.log())
            with game.keys(key, game.W): time.sleep(2.5); speeds[gait] = game.speed(6.4)      # positions arrive once a second, so a short sample is off by a third
            expect_log(start, f"pace clip=Bob_PogoHop{gait}", f"holding the {gait} key never played its clip; try a new tester, see USER in game.py"); time.sleep(1)
            game.teleport("dirt_field")
    print(f"real keys: run {speeds['Run']:.2f}, sprint {speeds['Sprint']:.2f} tiles/s")
    speeds["Sprint"] > speeds["Run"] * 1.1 or fail("holding the sprint key is not clearly faster than run")
    with game.riding("Stilts"):
        game.bot("smokesit", 1); time.sleep(4); game.bot("smokesit", "then"); time.sleep(3)
        with game.keys(game.W): time.sleep(0.5); climbs = game.bot("smokewhere"); time.sleep(3)
        "state=idle" in climbs and "Node: climb_stilts" in climbs or fail(f"a movement key during the climb onto the stilts starts it over: {climbs}")
        game.bot("smokesit", 1); time.sleep(4); game.bot("smokesit", "then"); time.sleep(3); game.bot("smokemap", 1); time.sleep(4); behind = game.bot("smokemap"); game.bot("smokemap", 0); time.sleep(1); after = game.bot("smokemap")
        (behind, after) == ("held true", "held false") or fail(f"the end of the climb onto the stilts lets the keys move a player behind the open map, or they stay held: {behind}, then {after}")
    game.teleport("dirt_field")
    with game.riding("RollerSkates"):
        for keys, glide in (((game.W,), "walk"), ((game.RUN, game.W), "run"), ((game.SPRINT, game.W), "run")):
            shoot.raise_window(); start = len(game.log())
            with game.keys(*keys): time.sleep(3)
            time.sleep(2); expect_log(start, f"coast {glide}", f"a skater who stops does not glide on as after a {glide}"); game.teleport("dirt_field")

def stage_play():
    if "--lose" in sys.argv:
        for clip in ("PogoHop", "PogoFall", "UniGetUp"): (RL / ".pzclient/mods" / MOD_ID / f"42/media/anims_X/Bob/Bob_{clip}.X").unlink()
        join(); check_lost_clip(); return
    join()
    walking = max(game.cruise(12), game.cruise(-12)); print(f"walking: {walking:.2f} tiles/s")      # one walk is noisy (path, loading chunks)
    walking > 1.6 or fail("the tester walks far too slowly to measure rides against (about 2.1 is right): are the feet hurt, or is there broken glass on the test field?")
    for item, name in (("PogoStick", "Pogo"), ("Tricycle", "Trike"), ("Unicycle", "Uni")): check_held(item, name, walking)
    check_dropped(); check_let_go(); check_bounces(); check_sounds(); check_streak(); check_fence_fall(); check_swap(); check_skates(walking); check_speed_setting(walking); check_extras(); check_one_ride(); check_stilts(walking); check_push(); check_pick_up(); check_snow(); check_window(); check_looks(); check_placed()
    if "--keys" in sys.argv: check_sprint_keys(); check_reading(); check_stride(); check_hazards()
    check_zombie()
    errors = [l for l in game.log().splitlines() if "(MOD:Impractical Transport)" in l and "ERROR" in l or re.search(r"ImpracticalTransport \w+ disabled:|lost the animation of", l)]
    errors and fail(f"{len(errors)} mod Lua errors in the client log, first: {errors[0][:200]}")
    (bad := server_errors()) and fail(f"{len(bad)} mod errors in the server log, first: {bad[0][:200]}")
    game.bot("smokecalm", 0)

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "static"
    "--no-static" in sys.argv or static()
    begun = time.time()
    try:
        if stage in ("server", "play"): stage_server()    # the server checksums scripts too, so any mod edit needs a full boot
        if stage == "play":
            stage_play()
            if "--keep" not in sys.argv: game.channel().close()
    finally: print(pc.why_gone(begun), end="")      # a game that was closed for lack of memory looks like any other failure
    print("PASS", stage)
