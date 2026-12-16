"""Lapisan 2D: langit, caption per kata, papan label, angka besar, lencana fakta, lalu gabung jadi MP4."""
import json
import math
import os
import random
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HURUF = os.path.join(ROOT, "aset", "Fredoka-var.ttf")
SOROT = (61, 245, 200)

LANGIT = dict(
    rumput=((86, 178, 255), (214, 242, 255), "awan"),
    laut=((9, 38, 92), (34, 150, 190), "gelembung"),
    salju=((120, 160, 215), (230, 240, 255), "salju"),
    pasir=((255, 160, 92), (255, 228, 160), "awan"),
    batu=((14, 12, 42), (78, 52, 128), "bintang"),
    otak=((38, 14, 78), (196, 78, 150), "bintang"),
    larang=((52, 8, 24), (238, 112, 66), "bintang"),
    mimpi=((8, 12, 44), (96, 64, 160), "bintang"),
    cinta=((46, 14, 66), (226, 82, 124), "hati"),
    kiwi=((60, 150, 90), (226, 246, 160), "awan"),
    sinyal=((3, 6, 26), (24, 96, 132), "bintang"),
)

_font = {}


def font(px):
    px = max(8, int(px))
    if px not in _font:
        f = ImageFont.truetype(HURUF, px)
        try:
            f.set_variation_by_name("Bold")
        except Exception:  # noqa: BLE001
            pass
        _font[px] = f
    return _font[px]


def lentur(x):
    x = min(1.0, max(0.0, x))
    c = 2.0
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


class Langit:
    def __init__(self, alas, W, H):
        atas, bawah, self.hiasan = LANGIT.get(alas, LANGIT["rumput"])
        garis = Image.new("RGB", (1, H))
        for y in range(H):
            u = y / (H - 1)
            garis.putpixel((0, y), tuple(int(a + (b - a) * u) for a, b in zip(atas, bawah)))
        self.dasar = garis.resize((W, H)).convert("RGBA")
        rng = random.Random(5)
        self.acak = [(rng.random(), rng.random(), rng.random()) for _ in range(60)]
        self.W, self.H = W, H

    def gambar(self, t):
        img = self.dasar.copy()
        lapis = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lapis)
        W, H = self.W, self.H
        s = W / 1080
        if self.hiasan == "hati":
            for a, b, c in self.acak[:26]:
                y = ((b - t * (0.02 + 0.035 * c)) % 1) * H
                x = a * W + math.sin(t * 1.3 + b * 20) * 18 * s
                r = (9 + 26 * c * c) * s
                w = (255, 190, 210, int(60 + 70 * (1 - c)))
                d.ellipse([x - r, y - r * 0.75, x, y + r * 0.25], fill=w)
                d.ellipse([x, y - r * 0.75, x + r, y + r * 0.25], fill=w)
                d.polygon([(x - r * 0.96, y - r * 0.05), (x + r * 0.96, y - r * 0.05), (x, y + r)], fill=w)
        elif self.hiasan == "awan":
            for i, (a, b, c) in enumerate(self.acak[:7]):
                x = ((a + t * (0.006 + 0.01 * c)) % 1.3 - 0.15) * W
                y = b * H * 0.6
                r = (50 + 60 * c) * s
                for dx, dy, k in ((0, 0, 1), (0.9, 0.2, 0.75), (-0.9, 0.25, 0.7)):
                    d.rounded_rectangle([x + dx * r - r * k, y + dy * r - r * k * 0.55, x + dx * r + r * k,
                                         y + dy * r + r * k * 0.55], radius=r * 0.3, fill=(255, 255, 255, 120))
        elif self.hiasan in ("gelembung", "salju"):
            naik = -1 if self.hiasan == "gelembung" else 1
            for a, b, c in self.acak:
                y = ((b + naik * t * (0.03 + 0.05 * c)) % 1) * H
                x = a * W + math.sin(t * 1.5 + b * 20) * 14 * s
                r = (5 + 16 * c * c) * s
                if naik < 0:
                    d.ellipse([x - r, y - r, x + r, y + r], outline=(200, 240, 255, 110), width=max(1, int(3 * s)))
                else:
                    d.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], fill=(255, 255, 255, 200))
        else:
            for a, b, c in self.acak:
                r = (1.5 + 3 * c) * s * (0.7 + 0.3 * math.sin(t * 3 + a * 30))
                d.rectangle([a * W - r, b * H - r, a * W + r, b * H + r], fill=(255, 255, 255, 190))
        img.alpha_composite(lapis)
        return img


def tulis(img, teks_warna, cx, cy, px, maks=None, garis=0.13, putar=0.0):
    """teks_warna = [(kata, warna)] ; satu atau dua baris, rata tengah di (cx, cy)"""
    f = font(px)
    maks = maks or img.width * 0.86
    spasi = f.getlength(" ")
    baris, lebar = [[]], 0
    for kata, w in teks_warna:
        p = f.getlength(kata)
        if baris[-1] and lebar + spasi + p > maks:
            baris.append([])
            lebar = 0
        lebar += p + (spasi if baris[-1] else 0)
        baris[-1].append((kata, w, p))
    tinggi = int(px * 1.12)
    g = max(2, int(px * garis))
    W = int(max(sum(p for _, _, p in b) + spasi * (len(b) - 1) for b in baris) + g * 4)
    H = tinggi * len(baris) + g * 4
    lapis = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lapis)
    for i, b in enumerate(baris):
        x = (W - sum(p for _, _, p in b) - spasi * (len(b) - 1)) / 2
        y = g * 2 + i * tinggi
        for kata, w, p in b:
            d.text((x, y + g * 0.55), kata, font=f, fill=(14, 20, 44, 255), stroke_width=g, stroke_fill=(14, 20, 44, 255))
            d.text((x, y), kata, font=f, fill=w + (255,), stroke_width=g, stroke_fill=(14, 20, 44, 255))
            x += p + spasi
    if putar:
        lapis = lapis.rotate(putar, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(lapis, (int(cx - lapis.width / 2), int(cy - lapis.height / 2)))


def potongan_caption(waktu):
    hasil = []
    for kal in waktu["kalimat"]:
        grup = []
        for k in kal["kata"]:
            grup.append(k)
            huruf = sum(len(x["kata"]) for x in grup)
            if len(grup) == 3 or huruf >= 13 or k["kata"][-1] in ".,!?:;":
                hasil.append(grup)
                grup = []
        if grup:
            hasil.append(grup)
    waktu_tampil = []
    for i, g in enumerate(hasil):
        akhir = hasil[i + 1][0]["a"] if i + 1 < len(hasil) else g[-1]["b"] + 0.5
        waktu_tampil.append((g[0]["a"], min(akhir, g[-1]["b"] + 0.6), g))
    return waktu_tampil


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lencana(img, t, data, waktu):
    W = img.width
    s = W / 1080
    idx = max([i for i, k in enumerate(waktu["kalimat"]) if k["mulai"] - 0.12 <= t] or [0])
    nomor = None
    for ad in data["adegan"][:idx + 1]:
        nomor = ad.get("fakta", nomor)
    jumlah = max([a.get("fakta", 0) for a in data["adegan"]] or [0])
    d = ImageDraw.Draw(img)
    if nomor:
        teks = "%s %d/%d" % (data.get("lencana") or ("FACT" if data.get("bahasa") == "en" else "FAKTA"), nomor, jumlah)
        f = font(44 * s)
        l = f.getlength(teks)
        x0, y0 = W / 2 - l / 2 - 36 * s, 150 * s
        d.rounded_rectangle([x0, y0 + 8 * s, x0 + l + 72 * s, y0 + 92 * s], radius=26 * s, fill=(14, 20, 44, 255))
        d.rounded_rectangle([x0, y0, x0 + l + 72 * s, y0 + 82 * s], radius=26 * s, fill=(255, 225, 77, 255))
        d.text((W / 2, y0 + 41 * s), teks, font=f, fill=(14, 20, 44, 255), anchor="mm")
    u = min(1, t / waktu["total"])              # garis kemajuan
    d.rectangle([0, 0, W, 12 * s], fill=(14, 20, 44, 120))
    d.rectangle([0, 0, W * u, 12 * s], fill=(61, 245, 200, 255))


def kartu(img, e):
    """Papan putih berisi tulisan/bentuk di koordinat layar 0-1. Tidak bergoyang (dipakai untuk tes mata)."""
    W, H = img.width, img.height
    s = W / 1080
    lapis = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lapis)
    gelap = (14, 20, 44, 255)
    x0, y0, x1, y1 = [v * (W if i % 2 == 0 else H) for i, v in enumerate(e["kotak"])]
    d.rounded_rectangle([x0, y0 + 14 * s, x1, y1 + 14 * s], radius=48 * s, fill=gelap)
    d.rounded_rectangle([x0, y0, x1, y1], radius=48 * s, fill=(255, 255, 255, 255), outline=gelap, width=max(1, int(8 * s)))
    for b in e["isi"]:
        x, y, w = b["x"] * W, b["y"] * H, _hex(b.get("warna", "#0e142c")) + (255,)
        r = b.get("r", 30) * s
        if b.get("bentuk") == "titik":
            d.ellipse([x - r, y - r, x + r, y + r], fill=w)
        elif b.get("bentuk") == "gelembung":       # balon chat: kiri (kiri=x) atau kanan (kanan=x)
            f = font(b.get("px", 70) * s)
            lebar, tinggi = f.getlength(b["t"]) + 80 * s, b.get("px", 70) * s * 1.6
            x0b = x if b.get("sisi") == "kiri" else x - lebar
            latar = _hex(b.get("latar", "#e8ebf5")) + (255,)
            d.rounded_rectangle([x0b, y - tinggi / 2, x0b + lebar, y + tinggi / 2], radius=min(tinggi / 2, 52 * s), fill=latar)
            d.text((x0b + lebar / 2, y), b["t"], font=f, fill=w, anchor="mm")
        elif b.get("bentuk") == "plus":
            t = r * 0.28
            d.rectangle([x - r, y - t, x + r, y + t], fill=w)
            d.rectangle([x - t, y - r, x + t, y + r], fill=w)
        else:
            f = font(b.get("px", 90) * s)
            teks = b["t"]
            if b.get("tanda"):                      # stabilo di belakang satu kata
                kata = teks.split()
                i = max(j for j, k in enumerate(kata) if k == b["tanda"]) if b.get("di") != "awal" else kata.index(b["tanda"])
                depan = " ".join(kata[:i]) + (" " if i else "")
                kiri = x - f.getlength(teks) / 2 + f.getlength(depan)
                lebar, tinggi = f.getlength(b["tanda"]), b.get("px", 90) * s * 0.58
                d.rounded_rectangle([kiri - 10 * s, y - tinggi, kiri + lebar + 10 * s, y + tinggi], radius=14 * s,
                                    fill=(255, 225, 77, 255))
            d.text((x, y), teks, font=f, fill=w, anchor="mm")
    k = 1.0 if e["diam"] else lentur(e["umur"] / 0.28)
    if not e["sambung"]:
        k *= min(1.0, max(0.0, e["sisa"] / 0.15))
    if k <= 0.05:
        return
    if abs(k - 1) > 0.005:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        kecil = lapis.resize((max(1, int(W * k)), max(1, int(H * k))), Image.BICUBIC)
        lapis = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        lapis.paste(kecil, (int(cx - cx * k), int(cy - cy * k)))
    img.alpha_composite(lapis)


def efek(img, daftar):
    W, H = img.width, img.height
    s = W / 1080
    for e in daftar:
        if e["jenis"] == "kartu":
            kartu(img, e)
            continue
        k = lentur(e["umur"] / 0.28) * min(1.0, max(0.0, e["sisa"] / 0.15))
        if k <= 0.05:
            continue
        if e["jenis"] == "angka":
            tulis(img, [(e["tulisan"], _hex(e["warna"]))], W / 2, H * e["y"], e.get("px", 250) * s * k, maks=W, garis=0.1,
                  putar=math.sin(e["umur"] * 5) * 4)
            continue
        ax, ay = e["x"] * W, e["y"] * H
        f = font(46 * s * max(0.3, k))
        l = f.getlength(e["tulisan"])
        px = min(W - l / 2 - 50 * s, max(l / 2 + 50 * s, ax + e["dx"] * W))
        py = min(H * 0.66, max(H * 0.14, ay + e["dy"] * H))
        d = ImageDraw.Draw(img)
        d.line([ax, ay, px, py], fill=(14, 20, 44, 255), width=max(2, int(11 * s)))
        d.line([ax, ay, px, py], fill=(255, 255, 255, 255), width=max(1, int(5 * s)))
        r = 13 * s
        d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=SOROT + (255,), outline=(14, 20, 44, 255), width=max(1, int(4 * s)))
        bw, bh = l / 2 + 30 * s, 40 * s * k
        d.rounded_rectangle([px - bw, py - bh + 8 * s, px + bw, py + bh + 8 * s], radius=18 * s, fill=(14, 20, 44, 255))
        d.rounded_rectangle([px - bw, py - bh, px + bw, py + bh], radius=18 * s, fill=(255, 255, 255, 255),
                            outline=(14, 20, 44, 255), width=max(1, int(4 * s)))
        d.text((px, py), e["tulisan"], font=f, fill=(14, 20, 44, 255), anchor="mm")


def gabung(folder, data, audio, keluaran):
    layar = json.load(open(os.path.join(folder, "layar.json")))
    waktu = json.load(open(os.path.join(folder, "waktu.json")))
    frames = layar["layar"]
    n = len(frames)
    contoh = Image.open(os.path.join(folder, "frames", "f00000.png"))
    W, H = contoh.size
    langit = Langit(data.get("alas", "rumput"), W, H)
    caps = potongan_caption(waktu)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                           "-r", str(layar["fps"]), "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "medium",
                           "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                           "-movflags", "+faststart", keluaran], stdin=subprocess.PIPE)
    contact = []
    tiap = max(1, int(round(layar["fps"] * 1.0)))
    for i in range(n):
        fr = frames[str(i)]
        t = fr["t"]
        img = langit.gambar(t)
        img.alpha_composite(Image.open(os.path.join(folder, "frames", "f%05d.png" % i)).convert("RGBA"))
        efek(img, fr["efek"])
        lencana(img, t, data, waktu)
        for a, b, g in caps:
            if a <= t < b:
                skala = 0.75 + 0.25 * lentur((t - a) / 0.18)
                tulis(img, [(k["kata"].upper(), SOROT if k["sorot"] else (255, 255, 255)) for k in g],
                      W / 2, H * 0.745, W * 0.085 * skala)
                break
        rgb = img.convert("RGB")
        ff.stdin.write(rgb.tobytes())
        if i % tiap == tiap // 2:
            contact.append((t, rgb.resize((216, 384))))
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg gagal")
    kolom = 6
    for hal in range(0, len(contact), 18):
        bagian = contact[hal:hal + 18]
        lembar = Image.new("RGB", (216 * kolom, 384 * ((len(bagian) + kolom - 1) // kolom)), "black")
        d = ImageDraw.Draw(lembar)
        for j, (t, im) in enumerate(bagian):
            x, y = j % kolom * 216, j // kolom * 384
            lembar.paste(im, (x, y))
            d.text((x + 6, y + 370), "%.1fs" % t, fill=(255, 255, 0))
        lembar.save(os.path.join(folder, "contact_%d.jpg" % (hal // 18 + 1)), quality=88)
