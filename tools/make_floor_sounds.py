"""Makes each ride's sound for the other floors out of the one for the street: a room's echo on a smooth floor, dull and softer on soft ground, more so on carpet.
  python tools/make_floor_sounds.py      needs numpy; run it after tools/make_sounds.py, or after a change to a ride in ImpracticalTransport_sounds.txt
Writes media/sound/<name>_<floor>_<n>.wav and the whole of media/scripts/ImpracticalTransport_floor_sounds.txt; ImpracticalTransportSounds.lua picks the floor."""
import pathlib, re, wave
import numpy as np
MEDIA = pathlib.Path(__file__).resolve().parents[1] / "Contents/mods/ImpracticalTransport/42/media"
RATE = 44100
# floor: (highest Hz that stays, dB) for a ride that hits the ground, and for one whose sound comes from the axle, which the floor changes less
DULL = {"Soft": ((700, -5), (2200, -4)), "Carpet": ((700, -4), (2000, -5))}      # carpet was nearly nothing: the owner took it for a floor without a sound
AXLE = {"trike_squeak", "uni_creak"}


def low(x, hz):
    """A gentle low-pass, 12 dB an octave."""
    n = len(x) + RATE // 5; return np.fft.irfft(np.fft.rfft(x, n) / (1 + (np.fft.rfftfreq(n, 1 / RATE) / hz)**2), n)


def room(x, wet=0.55, seconds=0.35):
    n = int(seconds * RATE); t = np.arange(n) / RATE
    echo = low(np.random.default_rng(1).normal(size=n) * np.exp(-6.9 * t / seconds), 3500)[:n]; echo[:RATE // 80] = 0; echo /= np.sqrt((echo**2).sum())
    m = len(x) + n; y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(echo, m), m) * wet; y[:len(x)] += x; return y * 10**(-2.5 / 20)      # the echo comes on top: any louder and the pogo stick is cut off


def on_floor(x, name, floor):
    if floor == "Smooth": return room(x)
    hz, db = DULL[floor][name in AXLE]; return low(x, hz) * 10**(db / 20)


if __name__ == "__main__":
    script = (MEDIA / "scripts/ImpracticalTransport_sounds.txt").read_text(encoding="utf-8"); blocks = []
    for sound, block in re.findall(r"    sound (\w+)\n(    \{.*?\n    \})", script, re.S):
        if sound.endswith("Horn"): continue
        for floor in ("Smooth", *DULL):
            for file in re.findall(r"file = media/(\S+?),", block):
                name, n = re.fullmatch(r"sound/(\w+)_(\d)\.wav", file).groups()
                with wave.open(str(MEDIA / file)) as w: assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATE); x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
                y = on_floor(x, name, floor); y = y[:np.flatnonzero(np.abs(y) > 0.001)[-1] + 1]; end = RATE // 100; y[-end:] *= np.linspace(1, 0, end)
                assert np.abs(y).max() < 1, f"{file} is cut off on {floor}"
                with wave.open(str(MEDIA / f"sound/{name}_{floor.lower()}_{n}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((y * 32767).astype("<i2").tobytes())
            blocks.append(f"    sound {sound}{floor}\n" + re.sub(r"_(\d)\.wav", rf"_{floor.lower()}_\1.wav", block))
    (MEDIA / "scripts/ImpracticalTransport_floor_sounds.txt").write_text(
        "module Base\n{\n    /* Written by tools/make_floor_sounds.py: the sounds of ImpracticalTransport_sounds.txt on other floors than the street. */\n" + "\n".join(blocks) + "\n}\n", encoding="utf-8", newline="\n")
    print("wrote", len(blocks), "sounds")
