"""Measures the mod's sounds beside the game's own, as loud and as often as they are played: for the UX director, who cannot hear. Needs no running game: the game's
own FMOD library plays both, into files.
  python scripts/compare_sounds.py [ride ...]      default: all five; writes previews/sounds/: table.md, sheet.png (6 seconds of each, low notes at the bottom), one .wav each
loud: the loudest tenth of a second, dB, weighted as an ear hears it; +10 is about twice as loud    steady: the average over the time it goes on, what gets on the nerves
a minute: how often it is played    length: from first to last moment within 20 dB of its loudest, with a ! if the next one starts before it ends    bright: the middle of its spectrum, Hz    tone: share of its strongest note; high = it beeps or rings; a squeak that slides in pitch stays low, see the picture
varies: loudest to softest repeat, dB. All at the rider's own ears, with every volume slider at full, camera zoomed in (zoomed
out, the game's footsteps lose another 6); distance, walls and rain are left out.
The .wav files are all turned down by the same 12 dB, or the loudest would be cut off. They hold the game's sounds: never commit or publish them."""
import ctypes as C, math, os, pathlib, re, sys, wave
import numpy as np
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME = pathlib.Path(os.environ.get("PZ_GAME", r"C:\Program Files (x86)\Steam\steamapps\common\ProjectZomboid"))
MEDIA = ROOT / "Contents/mods/ImpracticalTransport/42/media"
OUT = ROOT / "previews/sounds"
RATE, BLOCK, HITS, SHEET = 48000, 512, 8, 6      # samples a second, samples an update, repeats that are measured, seconds in the picture
ROOM = 8      # everything is written this much softer: a crash is over three times full scale, and the file would cut it off

RIDES = {"PogoStick": ("pogo", "PogoBounce"), "Tricycle": ("trike", "TrikeSqueak"), "Unicycle": ("uni", "UniCreak"), "RollerSkates": ("skates", "SkateRoll"), "Stilts": ("stilts", "StiltClonk")}
FEET = "Character/Foley/Footsteps"
STEP = lambda ground, pace: {"FootstepMaterial": ground, "CharacterMovementSpeed": pace, "ShoeType": "Sneakers"}
CAR = lambda speed, gear, rpm: {"VehicleSpeed": speed, "VehicleGear": gear, "VehicleRPM": rpm}
# name: (the game's event, its parameters, how often a minute it is played: a number, or "now and then", or a node of the game whose clip has the steps, or "goes on" for one that does not end by itself)
VANILLA = {
    "walk, road": (FEET, STEP("Concrete", "Walk"), "movement/defaultWalk"), "walk, grass": (FEET, STEP("Grass", "Walk"), "movement/defaultWalk"), "walk, wood": (FEET, STEP("Wood", "Walk"), "movement/defaultWalk"),
    "run, road": (FEET, STEP("Concrete", "Run"), "run/defaultRun"), "sprint, road": (FEET, STEP("Concrete", "Sprint"), "sprint/defaultSprint"),
    "car idling": ("Vehicle/Standard/Engine", CAR(0, "Neutral", 800), "goes on"), "car, 40 km/h": ("Vehicle/Standard/Engine", CAR(40, "Gear2", 2500), "goes on"),
    "car horn": ("Vehicle/Standard/Horn", {}, "goes on"), "car door": ("Vehicle/Standard/Door/Close", {}, "now and then"), "car crash, light": ("Vehicle/Crash/Light", {"VehicleSpeed": 20}, "now and then"),
    "bat, swing": ("Weapon/Melee/BluntLong/BaseballBat/Swing", {}, "now and then"), "bat on wood": ("Weapon/Melee/BluntLong/BaseballBat/Hit", {"MeleeHitSurface": "Wood"}, "now and then"),
    "bat on a zombie": ("Weapon/Melee/BluntLong/BaseballBat/Hit", {"MeleeHitSurface": "Body"}, "now and then"), "falling over": ("Character/Foley/BodyHitGround", {"FootstepMaterial": "Concrete"}, "now and then"),
    "hammering": ("Character/Survival/Carpentry/Hammering", {}, 9), "sawing": ("Character/Survival/Carpentry/Sawing", {}, "goes on"), "door, close": ("Object/WoodDoor/Close", {}, "now and then"),
}      # 9: ISBuildAction.lua waits 6 seconds before the next one


def must(result, what):
    if result: sys.exit(f"{what}: FMOD error {result}")


class Mixer:
    """The game's own FMOD, writing to a file as fast as it can. Every sound comes out at the volume the game would give it at the listener's ears."""
    def __init__(self, path):
        os.add_dll_directory(str(GAME)); self.core, self.studio = C.WinDLL(str(GAME / "fmod.dll")), C.WinDLL(str(GAME / "fmodstudio.dll"))
        self.path, self.system, self.low = path, C.c_void_p(), C.c_void_p()
        must(self.studio.FMOD_Studio_System_Create(C.byref(self.system), 0x00020309), "this FMOD is not the 2.3.9 of the last Zomboid build that was checked")
        self.studio.FMOD_Studio_System_GetCoreSystem(self.system, C.byref(self.low))
        must(self.core.FMOD_System_SetOutput(self.low, 5), "output to a file")
        must(self.core.FMOD_System_SetSoftwareFormat(self.low, RATE, 3, 0), "stereo"); must(self.core.FMOD_System_SetDSPBufferSize(self.low, BLOCK, 4), "buffer")
        must(self.studio.FMOD_Studio_System_Initialize(self.system, 256, 4, 0, C.c_char_p(str(path).encode())), "start")      # 4: an update is a block, nothing runs by itself
        for bank in ("ZomboidSound.strings.bank", "ZomboidSound.bank"):
            must(self.studio.FMOD_Studio_System_LoadBankFile(self.system, str(GAME / "media/sound/banks" / bank).encode(), 0, C.byref(C.c_void_p())), bank)

        self.everything = C.c_void_p(); self.core.FMOD_System_GetMasterChannelGroup(self.low, C.byref(self.everything))
        must(self.core.FMOD_ChannelGroup_SetVolume(self.everything, C.c_float(1 / ROOM)), "volume"); self.run(0.2)      # the volume slides there

    def run(self, seconds):
        for _ in range(round(seconds * RATE / BLOCK)): must(self.studio.FMOD_Studio_System_Update(self.system), "update")

    def now(self):
        """Samples written so far, by FMOD's own clock: loading a sound writes some too."""
        clock = C.c_ulonglong(); must(self.core.FMOD_ChannelGroup_GetDSPClock(self.everything, C.byref(clock), None), "clock"); return clock.value

    def event(self, name, values):
        """An instance, ready to start. A name or a value that the game no longer has ends the script."""
        kind, one = C.c_void_p(), C.c_void_p()
        must(self.studio.FMOD_Studio_System_GetEvent(self.system, f"event:/{name}".encode(), C.byref(kind)), name)
        self.studio.FMOD_Studio_EventDescription_LoadSampleData(kind); self.studio.FMOD_Studio_System_FlushSampleLoading(self.system)
        must(self.studio.FMOD_Studio_EventDescription_CreateInstance(kind, C.byref(one)), name)
        for key, value in values.items():
            must(self.studio.FMOD_Studio_EventInstance_SetParameterByNameWithLabel(one, key.encode(), value.encode(), 1) if isinstance(value, str)
                 else self.studio.FMOD_Studio_EventInstance_SetParameterByName(one, key.encode(), C.c_float(value), 1), f"{name}: {key}={value}")
        return one

    def play_event(self, name, values, seconds, skip=0):
        """The part of the file it is in: (first, last sample)."""
        one = self.event(name, values); must(self.studio.FMOD_Studio_EventInstance_Start(one), name); self.run(skip); start = self.now(); self.run(seconds); end = self.now()
        self.studio.FMOD_Studio_EventInstance_Stop(one, 1); self.studio.FMOD_Studio_EventInstance_Release(one); self.run(0.2); return start, end

    def play_file(self, path, volume, seconds):
        sound, channel = C.c_void_p(), C.c_void_p()
        must(self.core.FMOD_System_CreateSound(self.low, str(path).encode(), 0, None, C.byref(sound)), path)
        start = self.now(); must(self.core.FMOD_System_PlaySound(self.low, sound, None, 0, C.byref(channel)), path)
        self.core.FMOD_Channel_SetVolume(channel, C.c_float(volume)); self.run(seconds); end = self.now(); self.run(0.2); return start, end

    def close(self):
        end = self.now(); self.studio.FMOD_Studio_System_Release(self.system)
        with wave.open(str(self.path)) as f: samples = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2) / 32768
        must(int(abs(samples).max() > 0.99), "a sound is cut off, raise ROOM"); samples = samples * ROOM
        self.path.unlink(); must(abs(len(samples) - end) > 8 * BLOCK, f"the file is {len(samples)} samples long and the clock says {end}: every sound would be cut wrong"); return samples


def clips(sound):
    """[(file, volume)] of one of our sounds, from the sound scripts."""
    block = re.search(rf"sound ImpracticalTransport{sound}\s*\{{(.*?)\n    \}}", "".join(p.read_text(encoding="utf-8") for p in MEDIA.glob("scripts/*_sounds.txt")), re.S)[1]
    return [(MEDIA.parent / file, float(volume)) for file, volume in re.findall(r"file = (\S+?),.*?volume = ([\d.]+)", block)]


def a_minute(node, event):
    """How often an anim node's clip sets off the event: its events in one round of the clip, by how long the round lasts. Counted in the game on 2026-12-25: 3 % off at most."""
    text = node.read_text(encoding="utf-8"); clip = re.search(r"<m_AnimName>(.*?)<", text)[1]
    base = MEDIA if MEDIA in node.parents else GAME / "media"
    data = (base / "anims_X/Bob" / f"{clip}.X").read_text(encoding="latin1")
    seconds = max(map(int, re.findall(r"^\s*(\d+);\s*[34];", data, re.M))) / int(re.search(r"AnimTicksPerSecond\s*\{\s*(\d+)", data)[1])
    speed = re.search(r"<m_SpeedScale>(.*?)<", text)      # float() stops at the name of a variable, which some of the game's nodes have here
    return 60 * text.count(event) / seconds * (float(speed[1]) if speed else 1)


def weighted(samples):
    """The power as an ear hears it (the K curve of ITU-R BS.1770, at 48 kHz), one value a millisecond."""
    turn = np.exp(-2j * np.pi * np.fft.rfftfreq(len(samples), 1))
    curve = ((1.53512485958697 - 2.69169618940638 * turn + 1.19839281085285 * turn**2) / (1 - 1.69065929318241 * turn + 0.73248077421585 * turn**2)
             * (1 - 2 * turn + turn**2) / (1 - 1.99004745483398 * turn + 0.99007225036621 * turn**2))
    heard = np.fft.irfft(np.fft.rfft(samples, axis=0) * curve[:, None], len(samples), axis=0)
    power = (heard**2).sum(1); return power[:len(power) // 48 * 48].reshape(-1, 48).mean(1), heard


db = lambda power: 10 * math.log10(max(power, 1e-9))


def measure(hits, rate):
    """hits: the repeats, each alone; rate: how many a minute, or "now and then" or "goes on"."""
    loud, energy, length, spectrum = [], [], [], 0
    for hit in hits:
        power, heard = weighted(hit); tenth, smooth = (np.convolve(power, np.ones(n) / n, "same") for n in (100, 10)); heard_at = np.flatnonzero(smooth > smooth.max() / 100)
        loud.append(db(tenth.max())); energy.append(power.sum() / 1000); length.append((heard_at[-1] - heard_at[0] + 1) / 1000)
        spectrum = spectrum + np.abs(np.fft.rfft(heard.sum(1), RATE * 4))**2
    hz = np.fft.rfftfreq(RATE * 4, 1 / RATE); note = [spectrum[(hz >= f) & (hz < f * 2**(1 / 12))].sum() for f in 40 * 2**(np.arange(108) / 12)]      # semitones from 40 Hz to 20 kHz
    steady = db(np.mean(energy) * rate / 60) if isinstance(rate, (int, float)) else db(np.mean(energy) / (len(hits[0]) / RATE)) if rate == "goes on" else None
    return dict(loud=max(loud), steady=steady, rate=rate, length=None if rate == "goes on" else np.mean(length), bright=(hz * spectrum).sum() / spectrum.sum(), tone=100 * max(note) / sum(note), varies=max(loud) - min(loud) if len(hits) > 1 else None)


def in_use(hits, rate):
    """SHEET seconds as one hears them: the repeats at their rhythm."""
    out = np.zeros((SHEET * RATE, 2)); gap = 60 / rate if isinstance(rate, (int, float)) else 3 if rate == "now and then" else SHEET
    for n in range(math.ceil(SHEET / gap)):
        at = round(n * gap * RATE); hit = hits[n % len(hits)][:len(out) - at]; out[at:at + len(hit)] += hit
    return out


def picture(samples, width=900, height=88):
    """A spectrogram: time to the right, 60 Hz to 16 kHz upwards (every octave the same height), brighter = louder, over a range of 70 dB."""
    window = 2048; starts = np.linspace(0, len(samples) - window, width).astype(int)
    power = np.abs(np.fft.rfft(np.stack([samples[s:s + window].sum(1) for s in starts]) * np.hanning(window), axis=1))**2 / window**2
    rows = np.clip(np.round(np.geomspace(16000, 60, height) * window / RATE).astype(int), 1, window // 2)
    return Image.fromarray((np.clip((10 * np.log10(power[:, rows].T + 1e-12) + 90) / 70, 0, 1) * 255).astype(np.uint8))


def main(rides):
    tone = np.sin(2 * np.pi * 997 * np.arange(RATE) / RATE); assert abs(db(weighted(np.stack([tone, tone], 1))[0][100:-100].mean()) - 0.7) < 0.1      # the value that BS.1770 gives
    OUT.mkdir(parents=True, exist_ok=True); mixer, scenes = Mixer(OUT / "all.wav"), []
    def take(name, rate, plays):
        scenes.append((name, rate, [play() for play in plays]))
    for ride, pace in [(ride, pace) for ride in rides for pace in ("walk", "run")]:
        node, sound = RIDES[ride]; files = clips(sound); folder = "movement" if pace == "walk" else pace
        take(f"OURS {ride}, {pace}", a_minute(MEDIA / f"AnimSets/player/{folder}/{pace}_{node}.xml", "RideStep=true"), [lambda f=files[n % len(files)]: mixer.play_file(*f, 2) for n in range(HITS)])
    for ride, floor in [(ride, floor) for ride in rides for floor in ("Smooth", "Soft", "Carpet")]:
        node, sound = RIDES[ride]
        take(f"OURS {ride}, {floor}", a_minute(MEDIA / f"AnimSets/player/movement/walk_{node}.xml", "RideStep=true"), [lambda f=f: mixer.play_file(*f, 2) for f in clips(sound + floor)])
    if "Tricycle" in rides: take("OURS horn", "now and then", [lambda: mixer.play_file(*clips("TrikeHorn")[0], 2)])
    for name, (event, values, rate) in VANILLA.items():
        if isinstance(rate, str) and "/" in rate: rate = a_minute(GAME / f"media/AnimSets/player/{rate}.xml", "<m_EventName>Footstep")
        take(name, rate, [lambda: mixer.play_event(event, values, SHEET, skip=4)]      # past the starter of the car
             if rate == "goes on" else [lambda: mixer.play_event(event, values, 3)] * HITS)
    samples = mixer.close(); sheet = Image.new("L", (1060, 92 * len(scenes)), 255); draw = ImageDraw.Draw(sheet)
    table = ["| | loud | steady | a minute | length | bright | tone | varies |", "|---|---|---|---|---|---|---|---|"]
    for row, (name, rate, parts) in enumerate(scenes):
        hits = [samples[a:b] for a, b in parts]; m = measure(hits, rate); shown = lambda v, form: "" if v is None else format(v, form) if not isinstance(v, str) else v
        overlap = "!" if m["length"] and not isinstance(rate, str) and m["length"] > 60 / rate else ""
        table.append(f"| {name} | {m['loud']:.0f} | {shown(m['steady'], '.0f')} | {shown(rate, '.0f')} | {shown(m['length'], '.2f')}{overlap} | {m['bright']:.0f} | {m['tone']:.0f} % | {shown(m['varies'], '.0f')} |")
        heard = in_use(hits, rate); sheet.paste(picture(heard), (160, 92 * row + 2)); draw.text((4, 92 * row + 34), f"{name}\n{m['loud']:.0f} dB, {shown(rate, '.0f')}", fill=0)
        with wave.open(str(OUT / f"{re.sub('[^A-Za-z0-9]+', '_', name)}.wav"), "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(RATE); f.writeframes((np.clip(heard / 4, -1, 1) * 32767).astype("<i2").tobytes())
    sheet.save(OUT / "sheet.png"); (OUT / "table.md").write_text("\n".join(table) + "\n", encoding="utf-8"); print("\n".join(table)); print("wrote", OUT)


if __name__ == "__main__":
    if set(sys.argv[1:]) - set(RIDES): sys.exit(__doc__)
    main(sys.argv[1:] or list(RIDES))
