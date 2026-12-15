"""Original background score for the intro film, synthesised with numpy.

No samples or third-party recordings are used, so the result carries no
licensing obligations. D minor, about 64 bpm: i - VI - III - VII.
"""
import numpy as np

SR = 44100
A4 = 440.0
NOTE = {'C': -9, 'C#': -8, 'D': -7, 'D#': -6, 'E': -5, 'F': -4, 'F#': -3, 'G': -2, 'G#': -1, 'A': 0, 'Bb': 1, 'B': 2}
# Each chord: bass root, pad voicing, arpeggio tones.
CHORDS = [
    ('D2', ['D3', 'A3', 'F4', 'A4'], ['D4', 'F4', 'A4', 'D5', 'A4', 'F4']),
    ('Bb1', ['Bb2', 'F3', 'D4', 'F4'], ['Bb3', 'D4', 'F4', 'Bb4', 'F4', 'D4']),
    ('F2', ['F3', 'C4', 'A4', 'C5'], ['F4', 'A4', 'C5', 'F5', 'C5', 'A4']),
    ('C2', ['C3', 'G3', 'E4', 'G4'], ['C4', 'E4', 'G4', 'C5', 'G4', 'E4']),
]


def hz(name):
    letter, octave = name[:-1], int(name[-1])
    return A4 * 2 ** ((NOTE[letter] + 12 * (octave - 4)) / 12)


def tone(freq, seconds, harmonics=(1, .35, .12), detune=0.0):
    t = np.arange(int(seconds * SR)) / SR
    out = np.zeros_like(t)
    for n, amp in enumerate(harmonics, 1):
        for d in (-detune, detune) if detune else (0,):
            out += amp * np.sin(2 * np.pi * freq * n * (1 + d) * t + n)
    return out / (2 if detune else 1)


def envelope(n, attack, release):
    env = np.ones(n)
    a, r = min(n, int(attack * SR)), min(n, int(release * SR))
    env[:a] = np.linspace(0, 1, a) ** 2
    env[n - r:] *= np.linspace(1, 0, r) ** 2
    return env


def place(buf, sig, start):
    i = int(start * SR)
    if i >= len(buf):
        return
    sig = sig[:len(buf) - i]
    buf[i:i + len(sig)] += sig


def piano(freq, seconds=2.6):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    body = sum(a * np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (1.6 + k * .9)) for k, a in ((1, 1), (2, .42), (3, .18), (4, .08)))
    return body * np.minimum(1, t / .006)


def impact(seconds=3.0):
    t = np.arange(int(seconds * SR)) / SR
    f = 55 * np.exp(-t * .9) + 32
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6) * np.minimum(1, t / .01)


def reverb(x, seconds=3.2, mix=.32, seed=7):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / seconds)
    ir[:int(.02 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    wet = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:len(x)]
    return (1 - mix) * x + mix * wet


def lowpass(x, cutoff):
    # One-pole low-pass in the frequency domain (cheap and smooth).
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(spec / np.sqrt(1 + (f / cutoff) ** 4), len(x))


def compose(duration, accents=(), lift=(0, 0), outro=None):
    """Return stereo float32 audio of `duration` seconds.

    accents: times of low cinematic hits. lift: (start, end) of the brighter
    middle section with denser arpeggios. outro: time the music starts to resolve.
    """
    beat = 60 / 64
    bar = beat * 4
    n = int(duration * SR)
    pad, bass, keys, hits = (np.zeros(n) for _ in range(4))
    outro = outro or duration - 8
    bars = int(np.ceil(duration / bar))
    for b in range(bars):
        start = b * bar
        root, voicing, arp = CHORDS[b % 4] if start < outro else CHORDS[0]
        length = bar + 1.6
        for note in voicing:
            sig = tone(hz(note), length, (1, .28, .1, .04), detune=.0018)
            place(pad, sig * envelope(len(sig), 1.4, 1.8) * .16, start)
        sig = tone(hz(root), length, (1, .2))
        place(bass, sig * envelope(len(sig), .6, 1.5) * .34, start)
        intro = start < 7.5
        dense = lift[0] <= start < lift[1]
        if intro or start >= outro + bar:
            continue
        steps = 8 if dense else 4
        for s in range(steps):
            name = arp[s % len(arp)] if dense else arp[(0, 2, 3, 1)[s]]
            vel = (.20 if dense else .17) * (1.0 if s % (steps // 2) == 0 else .72)
            place(keys, piano(hz(name)) * vel, start + s * bar / steps)
            if dense and s % 4 == 2:
                up = name[:-1] + str(int(name[-1]) + 1)
                place(keys, piano(hz(up), 1.8) * .06, start + s * bar / steps + .01)
    for at in accents:
        place(hits, impact() * .55, at)
    # Final suspended chord that rings out.
    for note in ['D3', 'A3', 'E4', 'F4', 'A4', 'D5']:
        sig = tone(hz(note), 9, (1, .25, .08), detune=.0015)
        place(pad, sig * envelope(len(sig), 2.0, 6.0) * .12, outro)
    place(keys, piano(hz('D5'), 6) * .16, outro + .2)
    place(keys, piano(hz('A5'), 6) * .09, outro + .6)
    t = np.arange(n) / SR
    swell = .78 + .22 * np.clip((t - lift[0] + 4) / 6, 0, 1) * np.clip((lift[1] + 2 - t) / 4, 0, 1)
    pad = lowpass(pad, 1800) * swell
    left = reverb(pad * .9 + bass + keys * 1.05 + hits, mix=.34, seed=3)
    right = reverb(pad * 1.05 + bass + keys * .9 + hits, mix=.34, seed=11)
    mix = np.stack([left, right], 1)
    fade_in, fade_out = int(2.5 * SR), int(4.5 * SR)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)[:, None] ** 2
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None] ** 1.5
    mix /= np.max(np.abs(mix)) + 1e-9
    return (mix * .72).astype(np.float32)
