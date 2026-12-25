"""Synthesises every sound of the mod (original, pure Python stdlib), a few variants of each so that repeats do not sound identical; the sound script lists
them all and the engine picks one at random.
  python tools/make_sounds.py        writes Contents/mods/ImpracticalTransport/42/media/sound/<name>_<n>.wav (16-bit mono 22.05 kHz)
pogo_bounce: a spring "boing" with a thud; trike_squeak: a dry axle; uni_creak: hub tick and saddle creak; skate_roll: hard wheels over cracks;
stilt_clonk: a wooden pole on the ground; trike_horn: a rubber bulb horn, honk-honk."""
import math, pathlib, random, struct, wave
OUT = pathlib.Path(__file__).resolve().parents[1] / "Contents/mods/ImpracticalTransport/42/media/sound"
RATE = 22050
sine = lambda f, t: math.sin(2 * math.pi * f * t)


def times(seconds): return (i / RATE for i in range(int(RATE * seconds)))


def pogo_bounce(rnd):
    thud_f, ring_f, wob = rnd.uniform(70, 95), rnd.uniform(240, 340), rnd.uniform(18, 30)      # the landing, the spring, the spring's wobble (FM rate)
    out, noise = [], 0.0
    for t in times(0.38):
        thud = sine(thud_f * 1.8 * math.exp(-t * 14) + thud_f, t) * math.exp(-t * 16)
        ring = sum(math.sin(2 * math.pi * ring_f * k * t + 2.5 * sine(wob, t) * math.exp(-t * 9)) * a * math.exp(-t * d)
                   for k, a, d in ((1, 0.5, 11), (2.76, 0.3, 16), (5.4, 0.15, 24)))      # inharmonic partials = metal
        noise = 0.55 * noise + rnd.uniform(-1, 1)      # low-passed noise for the click
        out.append(1.4 * thud + 0.6 * ring + noise * math.exp(-t * 150) * 0.8)
    return out


def trike_squeak(rnd):
    """Two chirps, up and down again, whose pitch wavers as metal sticks and slips."""
    base, phase, out, length = rnd.uniform(1150, 1450), 0.0, [], 0.30
    for t in times(length):
        x = t / length
        phase += base * (1 + 0.35 * math.sin(math.pi * x) + 0.03 * sine(47, t)) / RATE
        gate = math.sin(math.pi * min(1, x / 0.45)) if x < 0.45 else 0.7 * math.sin(math.pi * (x - 0.5) / 0.5) if x > 0.5 else 0
        out.append(max(0, gate) * (math.sin(2 * math.pi * phase) + 0.4 * math.sin(4 * math.pi * phase) + 0.2 * math.sin(6 * math.pi * phase)))
    return out


def uni_creak(rnd):
    """A creak is a train of tiny clicks, each ringing the seat post; it starts with one louder tick of the hub."""
    ring, rate, out, since = rnd.uniform(620, 820), rnd.uniform(55, 75), [], 0.0
    for t in times(0.26):
        since += 1 / RATE
        if since > 1 / (rate * (1 + 1.2 * t / 0.26)): since = 0.0
        out.append(0.6 * sine(ring, since) * math.exp(-since * 260) * math.sin(math.pi * t / 0.26) + sine(1900, t) * math.exp(-t * 180))
    return out


def skate_roll(rnd):
    """Rumble of hard wheels, with the front and rear axle knocking over a crack."""
    out, low, mid, crack = [], 0.0, 0.0, rnd.uniform(0.05, 0.12)
    for t in times(0.42):
        n = rnd.uniform(-1, 1); low = 0.93 * low + 0.07 * n; mid = 0.6 * mid + 0.4 * n
        knock = sum(math.exp(-(t - at) * 90) * (sine(430, t - at) + 0.6 * mid) for at in (crack, crack + 0.075) if t >= at)
        out.append(math.sin(math.pi * t / 0.42) * (2.2 * low + 0.25 * mid) + 0.9 * knock)
    return out


def stilt_clonk(rnd):
    """A hollow wooden knock: a few inharmonic partials that die at once."""
    f, out, noise = rnd.uniform(210, 270), [], 0.0
    for t in times(0.20):
        noise = 0.7 * noise + rnd.uniform(-1, 1)
        out.append(sum(a * sine(f * k, t) * math.exp(-t * d) for k, a, d in ((1, 1.0, 34), (2.57, 0.6, 48), (4.9, 0.3, 80))) + 0.25 * noise * math.exp(-t * 200))
    return out


def trike_horn(rnd):
    """Honk-honk: a buzzing reed (many odd harmonics) that sags as the bulb empties."""
    f0, phase, out = rnd.uniform(300, 330), 0.0, []
    for t in times(0.62):
        x = (t % 0.31) / 0.31; blow = min(1, x / 0.06) * min(1, max(0, 0.82 - x) / 0.10)
        phase += f0 * (1.05 - 0.13 * x + 0.02 * sine(28, t)) / RATE
        out.append(blow * math.tanh(3 * sum(math.sin(2 * math.pi * k * phase) / k ** 0.7 for k in (1, 2, 3, 5, 7, 9)) / 2))
    return out


# how many variants, and how much softer the last one is than the first: the game's own footsteps differ by 2 to 5 dB from one to the next
SOUNDS = {pogo_bounce: (4, 0.3), trike_squeak: (4, 0.4), uni_creak: (4, 0.4), skate_roll: (4, 0.2), stilt_clonk: (4, 0.4), trike_horn: (1, 0)}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for make, (variants, softer) in SOUNDS.items():
        for k in range(1, variants + 1):
            samples = make(random.Random(k)); n, fade = len(samples), int(RATE * 0.02); peak = max(map(abs, samples))
            assert n > 1000 and peak > 0
            level = 0.95 * (1 - softer * (k - 1) / max(1, variants - 1))
            samples = [v / peak * level * min(1, (n - i) / fade) for i, v in enumerate(samples)]      # the first of every sound is equally loud; the sound script sets the mix
            with wave.open(str(OUT / f"{make.__name__}_{k}.wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
                w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in samples))
        print("wrote", make.__name__, variants)
