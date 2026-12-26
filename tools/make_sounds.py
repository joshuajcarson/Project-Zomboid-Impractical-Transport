"""Cuts every sound of the mod out of open recordings, a few variants of each so that repeats do not sound identical; the sound script lists them all and
the engine picks one at random. Who recorded them, and under which license: CREDITS.txt beside them.
  blender -b --factory-startup -P tools/make_sounds.py -- <folder>      writes Contents/mods/ImpracticalTransport/42/media/sound/<name>_<n>.wav (16-bit mono)
The folder holds <number>.mp3 for each number below: the player's "hq" preview of freesound.org/s/<number>. Blender is only here to read MP3.
Then run tools/make_floor_sounds.py: the other floors are made out of these."""
import pathlib, sys, wave
import aud, numpy as np
OUT = pathlib.Path(__file__).resolve().parents[1] / "Contents/mods/ImpracticalTransport/42/media/sound"
RATE = 44100
LOUD = int(RATE * 0.05)      # the ear takes about this long to judge how loud something is

# name: recording, lowest Hz to keep (below it is only the room and the hand), how much softer the last variant is, [(start, seconds) of each variant]
# The game's own footsteps differ by 2 to 5 dB from one to the next.
SOUNDS = {
    "pogo_bounce": (94181, 50, 0.35, [(0.85, 0.48), (1.43, 0.48), (2.52, 0.48), (4.81, 0.48)]),
    "trike_squeak": (540467, 400, 0.4, [(2.80, 0.40), (4.05, 0.40), (17.70, 0.42), (4.85, 0.40)]),
    "uni_creak": (276473, 150, 0.4, [(4.75, 0.30), (5.98, 0.30), (7.44, 0.30), (8.32, 0.24)]),
    "skate_roll": (141462, 50, 0.4, [(0.26, 0.42), (0.80, 0.42), (1.77, 0.42), (2.25, 0.40)]),
    "stilt_clonk": (739192, 50, 0.25, [(4.15, 0.25), (5.40, 0.25), (6.53, 0.25), (7.68, 0.25)]),
    "trike_horn": (188039, 100, 0, [(0.0, 0.70)]),
}


def loudness(x): return np.sqrt(np.convolve(x * x, np.ones(LOUD) / LOUD, "valid").max())


def cut(x, start, seconds, lowest, hit):
    a = int(start * RATE)
    if hit:      # begin 5 ms before the hit, not at the time read off a picture
        near = x[max(0, a - RATE // 12):a + RATE // 12]; rise = np.sqrt(np.convolve(near * near, np.ones(88) / 88, "same"))
        a = max(0, a - RATE // 12) + max(0, int(np.argmax(rise > 0.35 * rise.max())) - RATE // 200)
    y = x[a:a + int(seconds * RATE)]; n = len(y); f = np.fft.rfft(y); f[np.fft.rfftfreq(n, 1 / RATE) < lowest] = 0; y = np.fft.irfft(f, n)
    up, down = RATE // 250, int(min(0.12, seconds * 0.4) * RATE)
    y[:up] *= np.linspace(0, 1, up); y[-down:] *= np.linspace(1, 0, down) ** 2
    return y / loudness(y)


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[-1])
    for name, (number, lowest, softer, cuts) in SOUNDS.items():
        x = aud.Sound(str(folder / f"{number}.mp3")).rechannel(1).resample(RATE, True).data()[:, 0].astype(float)
        cuts = [cut(x, *c, lowest, name in ("pogo_bounce", "stilt_clonk")) * (1 - softer * i / max(1, len(cuts) - 1)) for i, c in enumerate(cuts)]
        full = 0.95 / max(np.abs(c).max() for c in cuts)      # as loud as the file allows; the sound script sets the mix
        for i, c in enumerate(cuts, 1):
            with wave.open(str(OUT / f"{name}_{i}.wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((c * full * 32767).astype("<i2").tobytes())
        print("wrote", name, len(cuts))
