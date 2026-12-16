"""Narasi per kalimat + waktu tiap kata -> audio/narasi.wav dan waktu.json."""
import asyncio
import json
import os
import re
import subprocess
import time

import numpy as np

SR = 48000
JEDA = 0.16        # jeda antar kalimat (detik)
AWAL = 0.15        # hening sebelum kalimat pertama
EKOR = 1.3         # waktu setelah kalimat terakhir
SUARA = dict(id="id-ID-ArdiNeural", en="en-US-AndrewNeural")      # narator bawaan per bahasa
KECEPATAN = dict(id=1.14, en=1.08)


def bersih(kata):
    return re.sub(r"[^0-9a-z]", "", kata.lower())


def token(teks):
    """'Gurita punya *tiga jantung*!' -> [(tampilan, disorot)]"""
    hasil, sorot = [], False
    for kata in teks.split():
        mulai = sorot or kata.startswith("*")
        sorot = mulai and kata.count("*") % 2 == (0 if sorot else 1)
        if kata.count("*") >= 2:
            sorot = False
        hasil.append((kata.replace("*", ""), mulai))
    return hasil


def ucap(teks, suara, kecepatan, coba=5):
    """Layanan suara gratis kadang memutus sambungan: ulangi beberapa kali."""
    for i in range(coba):
        try:
            return asyncio.run(_ucap(teks, suara, kecepatan))
        except Exception as e:  # noqa: BLE001
            if i == coba - 1:
                raise
            print("suara gagal (%s), ulang %d/%d" % (type(e).__name__, i + 2, coba))
            time.sleep(2 + 3 * i)


async def _ucap(teks, suara, kecepatan):
    import edge_tts
    rate = "%+d%%" % round((kecepatan - 1) * 100)
    c = edge_tts.Communicate(teks, suara, rate=rate, boundary="WordBoundary")
    mp3, kata = bytearray(), []
    async for bagian in c.stream():
        if bagian["type"] == "audio":
            mp3 += bagian["data"]
        elif bagian["type"] == "WordBoundary":
            kata.append((bagian["text"], bagian["offset"] / 1e7, bagian["duration"] / 1e7))
    return bytes(mp3), kata


def _pcm(mp3):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                       input=mp3, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def _cocokkan(toks, kata, mulai, lama):
    """Beri tiap token waktu [mulai, selesai] dari WordBoundary."""
    waktu, j = [], 0
    for tampil, sorot in toks:
        kunci, t = bersih(tampil), None
        for k in range(j, min(j + 4, len(kata))):
            b = bersih(kata[k][0])
            if b and kunci and (b in kunci or kunci in b):
                t = (kata[k][1], kata[k][1] + kata[k][2])
                j = k + 1
                while j < len(kata) and bersih(kata[j][0]) and bersih(kata[j][0]) in kunci[len(b):]:
                    t = (t[0], kata[j][1] + kata[j][2])
                    j += 1
                break
        waktu.append([tampil, sorot, t])
    for i, w in enumerate(waktu):        # isi yang tidak cocok dengan perkiraan
        if w[2] is None:
            a = waktu[i - 1][2][1] if i else 0.05
            w[2] = (a, min(lama, a + 0.3))
    return [dict(kata=w, sorot=s, a=round(mulai + t[0], 3), b=round(mulai + t[1], 3)) for w, s, t in waktu]


def buat(folder, data):
    bahasa = data.get("bahasa", "id")
    suara = data.get("suara") or SUARA[bahasa]
    kecepatan = float(data.get("kecepatan", KECEPATAN[bahasa]))
    potongan, kalimat, t = [np.zeros(int(AWAL * SR), np.float32)], [], AWAL
    for ad in data["adegan"]:
        toks = token(ad["teks"])
        polos = " ".join(w for w, _ in toks)
        mp3, kata = ucap(polos, suara, kecepatan)
        x = _pcm(mp3)
        keras = np.flatnonzero(np.abs(x) > 0.012)
        if not len(keras):
            raise RuntimeError("suara kosong untuk: " + polos)
        a = max(0, keras[0] - int(0.03 * SR))
        b = min(len(x), keras[-1] + int(0.08 * SR))
        x = x[a:b]
        lama = len(x) / SR
        kata = [(k, max(0.0, off - a / SR), d) for k, off, d in kata]
        kalimat.append(dict(mulai=round(t, 3), lama=round(lama, 3), kata=_cocokkan(toks, kata, t, lama)))
        diam = JEDA + float(ad.get("jeda", 0))
        potongan += [x, np.zeros(int(diam * SR), np.float32)]
        t += lama + diam
    potongan.append(np.zeros(int(EKOR * SR), np.float32))
    total = t + EKOR
    audio = np.concatenate(potongan)
    audio *= 0.9 / max(1e-4, np.abs(audio).max())
    os.makedirs(os.path.join(folder, "audio"), exist_ok=True)
    simpan_wav(os.path.join(folder, "audio", "narasi.wav"), audio)
    json.dump(dict(total=round(total, 3), kalimat=kalimat), open(os.path.join(folder, "waktu.json"), "w"),
              ensure_ascii=False, indent=1)
    print("narasi %.1f detik, %d kalimat (%s)" % (total, len(kalimat), suara))


def simpan_wav(path, x):
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
