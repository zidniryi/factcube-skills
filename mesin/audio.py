"""Efek suara + musik latar dibuat dari nol (tanpa file orang lain), lalu dicampur dengan narasi."""
import os
import wave

import numpy as np

from suara import SR, simpan_wav


def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(x, naik=0.005, turun=6.0):
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / naik) * np.exp(-t * turun)


def _sapu(f0, f1, d):
    t = _t(d)
    f = f0 * (f1 / f0) ** (t / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def pop():
    return _env(_sapu(380, 900, 0.14), 0.004, 22) * 0.6


def jatuh():
    return _env(_sapu(1100, 180, 0.28), 0.01, 7) * 0.4


def wus():
    rng = np.random.default_rng(3)
    d = 0.45
    n = rng.standard_normal(int(d * SR))
    k = 90
    n = np.convolve(n, np.ones(k) / k, mode="same")
    return n * np.sin(np.pi * _t(d) / d) ** 2 * 1.6


def ding():
    t = _t(0.7)
    return _env(np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 1976 * t), 0.003, 6) * 0.25


def detak():
    a = _env(_sapu(90, 45, 0.16), 0.004, 18)
    return np.concatenate([a, np.zeros(int(0.08 * SR)), a * 0.7]) * 0.9


def blub():
    keluar = np.zeros(int(0.5 * SR))
    for i, f in enumerate((300, 420, 360)):
        b = _env(_sapu(f, f * 2.2, 0.09), 0.01, 20)
        a = int(i * 0.13 * SR)
        keluar[a:a + len(b)] += b * 0.45
    return keluar


def kilau():
    keluar = np.zeros(int(0.8 * SR))
    for i, f in enumerate((1046, 1318, 1568, 2093)):
        b = _env(np.sin(2 * np.pi * f * _t(0.3)), 0.004, 12) * 0.18
        a = int(i * 0.07 * SR)
        keluar[a:a + len(b)] += b
    return keluar


def henti():
    return _env(_sapu(220, 70, 0.6), 0.01, 3.5) * 0.45


SFX = dict(pop=pop, jatuh=jatuh, wus=wus, ding=ding, detak=detak, blub=blub, kilau=kilau, henti=henti)


def musik(total):
    """Alunan ringan: akor lembut + petikan marimba, 96 bpm."""
    n = int(total * SR)
    x = np.zeros(n)
    ketuk = 60 / 96
    akor = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    pola = [0, 2, 1, 2, 0, 1, 2, 1]
    bar = ketuk * 4
    for i in range(int(total / bar) + 1):
        nada = akor[i % 4]
        a = int(i * bar * SR)
        t = _t(bar)
        pad = sum(np.sin(2 * np.pi * f / 2 * t) for f in nada) * np.sin(np.pi * t / bar) ** 0.6 * 0.10
        x[a:a + len(pad)] += pad[:max(0, n - a)]
        for j, p in enumerate(pola):
            b = int((i * bar + j * ketuk / 2) * SR)
            if b >= n:
                break
            tt = _t(0.45)
            f = nada[p] * 2
            petik = _env(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 4 * tt) * np.exp(-tt * 25), 0.004, 11)
            x[b:b + len(petik)] += petik[:n - b] * 0.16
    return x


def campur(folder, total, bunyi):
    """bunyi = [(detik, nama_sfx)]"""
    with wave.open(os.path.join(folder, "audio", "narasi.wav")) as w:
        vo = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32767
    n = int(total * SR)
    out = np.zeros(n)
    out[:min(n, len(vo))] += vo[:n]
    m = musik(total)
    k = int(0.15 * SR)
    keras = np.convolve(np.abs(out), np.ones(k) / k, mode="same")
    m *= 0.55 - 0.3 * np.clip(keras / 0.08, 0, 1)          # musik mengecil saat narator bicara
    fade = np.minimum(1, (total - np.arange(n) / SR) / 0.8)
    out += m * fade
    for det, nama in bunyi:
        s = SFX[nama]() * 0.55
        a = int(det * SR)
        if 0 <= a < n:
            out[a:a + len(s)] += s[:n - a]
    out = np.tanh(out * 1.1) / np.tanh(1.1)
    path = os.path.join(folder, "audio", "campur.wav")
    simpan_wav(path, out * 0.97)
    return path
