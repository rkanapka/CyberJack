"""Builds the two music loops. All notes and sounds are made here, with no samples.

    pip install numpy scipy soundfile
    python tools/make_music.py

Everything is mixed into a circular buffer: echoes past the end land on the
start, so each track loops without a gap.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

RATE = 44100
OUT = Path(__file__).parent.parent / "sounds"
noise = np.random.default_rng(2077)


def freq(note):
    return 440 * 2 ** ((note - 69) / 12)


def band(signal, kind, cutoff, order=2):
    return sosfilt(butter(order, cutoff, kind, fs=RATE, output="sos"), signal)


def fade(length, attack, release):
    t = np.arange(int((length + release) * RATE)) / RATE
    return np.clip(t / attack, 0, 1) * np.clip((length + release - t) / release, 0, 1)


@lru_cache(None)
def saw(note, length, attack=0.005, release=0.08, bright=5000, close=0.0, detune=0.0, vibrato=0.0):
    """Saw wave from separate harmonics. `close` makes high ones fade faster."""
    env = fade(length, attack, release)
    t = np.arange(len(env)) / RATE
    out = np.zeros_like(t)
    for cents in ([-detune, 0, detune] if detune else [0]):
        base = freq(note + cents / 100)
        wobble = vibrato * np.clip(t / 0.4 - 0.5, 0, 1) * np.sin(2 * np.pi * 5.2 * t) / 5.2
        phase = 2 * np.pi * base * t + base * 0.06 * wobble + cents * 1.7
        for k in range(1, min(60, int(16000 / base)) + 1):
            level = 1 / k / np.sqrt(1 + (k * base / bright) ** 4)
            if level > 0.0008:
                out += level * np.sin(k * phase) * (np.exp(-close * k * t) if close else 1)
    return out * env / (3 if detune else 1) ** 0.5


@lru_cache(None)
def bell(note, length=2.2):
    t = np.arange(int(length * RATE)) / RATE
    f = freq(note)
    mod = 1.6 * np.exp(-5 * t) * np.sin(2 * np.pi * f * 3.01 * t)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-2.4 * t) * np.clip(t / 0.004, 0, 1)


def kick(deep=False):
    t = np.arange(int(0.5 * RATE)) / RATE
    low = 38 if deep else 46
    phase = 2 * np.pi * (low * t + 130 / 32 * (1 - np.exp(-32 * t)))
    return np.tanh(1.8 * np.sin(phase) * np.exp(-(5 if deep else 8) * t)) * np.clip((0.5 - t) / 0.05, 0, 1)


def snare():
    t = np.arange(int(0.34 * RATE)) / RATE
    hiss = band(noise.standard_normal(len(t)), "bandpass", [900, 8500])
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-26 * t)
    gate = np.clip((0.24 - t) / 0.03, 0, 1)
    return (0.55 * hiss * np.exp(-7 * t) + 0.7 * body) * gate


def hat(opened=False):
    t = np.arange(int((0.22 if opened else 0.06) * RATE)) / RATE
    return band(noise.standard_normal(len(t)), "highpass", 7500) * np.exp(-(16 if opened else 75) * t)


def riser(length):
    t = np.linspace(0, 1, int(length * RATE))
    hiss = noise.standard_normal(len(t))
    return (band(hiss, "bandpass", [400, 2000]) * (1 - t) + band(hiss, "highpass", 3000) * t) * t**2.5


class Track:
    def __init__(self, bpm, bars):
        self.beat = 60 / bpm
        self.size = round(bars * 4 * self.beat * RATE)
        self.buses = {}

    def add(self, bus, sound, beat, level=1.0, pan=0.0):
        """Add a mono sound at a beat. It wraps round the end of the loop."""
        out = self.buses.setdefault(bus, np.zeros((2, self.size)))
        at = (round(beat * self.beat * RATE) + np.arange(len(sound))) % self.size
        out[0, at] += sound * level * np.cos((pan + 1) * np.pi / 4)
        out[1, at] += sound * level * np.sin((pan + 1) * np.pi / 4)

    def wash(self, bus, impulse):
        """Circular convolution, so echoes also wrap round."""
        kernel = np.zeros((2, self.size))
        kernel[:, : impulse.shape[1]] = impulse
        return np.fft.irfft(np.fft.rfft(self.buses[bus]) * np.fft.rfft(kernel), self.size)

    def reverb(self, bus, amount, seconds=2.2):
        t = np.arange(int(seconds * 1.4 * RATE)) / RATE
        tail = noise.standard_normal((2, len(t))) * np.exp(-6.9 * t / seconds)
        tail = band(band(tail, "lowpass", 5200), "highpass", 250)
        self.buses[bus] += self.wash(bus, tail / np.sqrt((tail**2).sum(1, keepdims=True))) * amount

    def delay(self, bus, beats, amount):
        gap = int(beats * self.beat * RATE)
        impulse = np.zeros((2, gap * 7))
        for i in range(1, 7):
            impulse[i % 2, gap * i] = amount**i
            impulse[1 - i % 2, gap * i] = 0.35 * amount**i
        self.buses[bus] += self.wash(bus, impulse)

    def duck(self, buses, beats, depth):
        """Turn a bus down for a moment on every kick."""
        t = np.arange(int(self.beat * RATE)) / RATE
        dip = 1 - depth * np.exp(-((t / 0.13) ** 2))
        gain = np.ones(self.size)
        for beat in beats:
            at = (round(beat * self.beat * RATE) + np.arange(len(dip))) % self.size
            gain[at] = np.minimum(gain[at], dip)
        for bus in buses:
            self.buses[bus] *= gain

    def save(self, name, loudness):
        mix = sum(self.buses.values())
        spectrum = np.fft.rfft(mix)  # remove rumble below 28 Hz
        spectrum[:, : int(28 * self.size / RATE)] = 0
        mix = np.fft.irfft(spectrum, self.size)
        for _ in range(4):  # soft limit, then come back to the target level
            mix *= loudness / np.sqrt((mix**2).mean())
            mix = 0.85 * np.tanh(mix / 0.85)
        # libsndfile can crash on one large Vorbis write, so write in blocks
        with soundfile.SoundFile(OUT / name, "w", RATE, 2, format="OGG", subtype="VORBIS") as file:
            for start in range(0, self.size, 8192):
                file.write(mix.T[start : start + 8192])


MINOR, MAJOR = (0, 7, 12, 15, 19), (0, 7, 12, 16, 19)


def make_game():
    """"Neon Dealer": 108 BPM, E minor, 40 bars."""
    track = Track(108, 40)
    beat = track.beat
    chords = [(40, MINOR), (40, MINOR), (36, MAJOR), (38, MAJOR),
              (40, MINOR), (43, MAJOR), (36, MAJOR), (35, MAJOR)]
    bass_line = [0, None, 0, 12, 0, 0, None, 12, 0, None, 0, 12, 0, 10, 12, 7]
    arp_line = [2, 3, 4, 3, 2, 4, 3, 1, 2, 3, 4, 2, 3, 4, 3, 4]
    # (beat, length, note) over 8 bars
    melody = [
        (0, 1.5, 71), (1.5, 0.5, 74), (2, 2, 76), (5, 0.5, 79), (5.5, 0.5, 78), (6, 1.5, 74),
        (8, 1.5, 72), (9.5, 0.5, 76), (10, 1.5, 79), (12, 1.5, 78), (13.5, 2, 74),
        (16, 1, 76), (17, 0.5, 79), (17.5, 2, 83), (20, 1.5, 81), (21.5, 0.5, 79), (22, 1.5, 74),
        (24, 1, 76), (25, 1, 79), (26, 1.5, 76), (28, 1.5, 75), (29.5, 2, 78),
    ]
    kicks = []
    for bar in range(40):
        section, start = bar // 8, bar * 4
        root, shape = chords[bar % 8]
        breakdown = section == 3
        env = fade(beat * 0.2, 0.006, beat * 0.04)
        sub_note = np.sin(2 * np.pi * freq(root) * np.arange(len(env)) / RATE) * env

        for step, move in enumerate(bass_line):
            if move is None or (breakdown and step % 8):
                continue
            if move == 10 and shape is MAJOR:
                move = 12
            accent = 1 if step % 4 == 0 else 0.8
            track.add("bass", saw(root + move, beat * 0.22, bright=1500 + 350 * section, close=3.0), start + step / 4, 0.62 * accent)
            if move == 0:
                track.add("sub", sub_note, start + step / 4, 0.4)

        if section != 0 or bar >= 4:
            for i, move in enumerate(shape[1:]):
                track.add("pad", saw(root + 12 + move, beat * 4, 0.25, 0.5, bright=1900, detune=9), start, 0.085, (-0.7, 0.7, -0.35, 0.35)[i])
        if section in (1, 3, 4) or bar >= 20:
            for step, index in enumerate(arp_line):
                track.add("arp", saw(root + 24 + shape[index], beat * 0.16, bright=4200, close=1.0), start + step / 4, 0.23, 0.5 if step % 2 else -0.5)

        if not breakdown:
            for i in range(4):
                kicks.append(start + i)
                track.add("drums", kick(), start + i, 0.72)
            if bar >= 2:
                for i in (1, 3):
                    track.add("snare", snare(), start + i, 0.9)
            for step in range(16):
                if section or step % 4 == 2:
                    track.add("drums", hat(step % 4 == 2), start + step / 4, 0.3 if step % 4 == 2 else 0.17, 0.25)
        elif bar >= 28:
            hits = 4 if bar < 30 else 8 if bar < 31 else 16
            for i in range(hits):
                track.add("snare", snare(), start + i * 4 / hits, 0.16 + 0.08 * (bar - 28))

    for first in (16, 32):
        for at, length, note in melody:
            track.add("lead", saw(note, length * beat * 0.92, 0.02, 0.12, bright=3400, detune=7, vibrato=1.0), first * 4 + at, 0.3)
    for bar in (8, 16, 32):
        track.add("fx", riser(beat * 8), bar * 4 - 8, 0.14)
        track.add("fx", kick(deep=True), bar * 4, 0.6)

    track.reverb("snare", 0.45, 1.3)
    track.reverb("pad", 0.5)
    track.delay("arp", 0.75, 0.42)
    track.delay("lead", 0.75, 0.36)
    track.reverb("lead", 0.35)
    track.reverb("fx", 0.6)
    track.duck(["bass", "sub", "pad", "arp"], kicks, 0.75)
    track.save("music_game.ogg", 0.13)


def make_menu():
    """"Night Wires": 76 BPM, D minor, 24 bars."""
    track = Track(76, 24)
    beat = track.beat
    chords = [(38, MINOR), (34, MAJOR), (31, MINOR), (33, MAJOR),
              (38, MINOR), (41, MAJOR), (36, MAJOR), (34, MAJOR)]
    # (beat, note) over 8 bars
    melody = [(0.5, 74), (1.5, 77), (2, 81), (5, 79), (6, 77), (8.5, 74), (10, 70), (11, 74),
              (13, 73), (14, 76), (16.5, 81), (18, 77), (21, 84), (22, 81), (24.5, 79), (26, 76),
              (28.5, 77), (30, 74)]
    kicks = []
    for bar in range(24):
        start = bar * 4
        root, shape = chords[bar % 8]
        for i, move in enumerate(shape[1:]):
            track.add("pad", saw(root + 12 + move, beat * 4, 0.9, 1.3, bright=1300, detune=11), start, 0.1, (-0.8, 0.8, -0.4, 0.4)[i])
        t = np.arange(int(beat * 3.8 * RATE)) / RATE
        low = np.sin(2 * np.pi * freq(root) * t) + 0.35 * np.sin(4 * np.pi * freq(root) * t)
        track.add("sub", low * np.clip(t / 0.05, 0, 1) * np.clip((t[-1] - t) / 0.4, 0, 1), start, 0.24)
        if bar >= 4:
            for step in range(8):
                note = root + 24 + shape[(1, 2, 3, 4, 3, 2, 4, 3)[step]]
                track.add("arp", saw(note, beat * 0.3, bright=3000, close=1.4), start + step / 2, 0.24, 0.6 if step % 2 else -0.6)
        if 8 <= bar < 22:
            for at in (0, 2.5):
                kicks.append(start + at)
                track.add("drums", kick(deep=True), start + at, 0.7)
            track.add("snare", snare(), start + 2, 0.6)
            for step in range(8):
                track.add("drums", hat(), start + step / 2, 0.16 if step % 2 else 0.09, -0.3)
    for first in (0, 8, 16):
        for at, note in melody:
            track.add("bell", bell(note), first * 4 + at, 0.3, 0.3 * np.sin(at))
    track.add("fx", riser(beat * 8), 24, 0.13)

    track.delay("bell", 0.75, 0.5)
    track.reverb("bell", 0.7, 3.5)
    track.delay("arp", 0.75, 0.45)
    track.reverb("pad", 0.7, 3.5)
    track.reverb("snare", 0.9, 2.5)
    track.reverb("fx", 0.6)
    track.duck(["pad", "sub", "arp"], kicks, 0.45)
    track.save("music_menu.ogg", 0.11)


if __name__ == "__main__":
    make_menu()
    make_game()
