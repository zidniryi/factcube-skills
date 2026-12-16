#!/usr/bin/env python3
"""Kubus Fakta: video vertikal "fakta unik" di atas pulau kubus. Jalankan lewat ./kubus

    ./kubus baru <nama> --judul "..."     buat folder video dengan contoh fakta.json
    ./kubus cek <nama>                    periksa fakta.json (kata pemicu, benda, model)
    ./kubus suara <nama>                  narasi + waktu tiap kata
    ./kubus preview <nama>                render kecil cepat + lembar kontak
    ./kubus final <nama>                  1080x1920 -> video/<nama>/hasil.mp4
    ./kubus benda                         daftar model yang tersedia

Bahasa video: ./kubus baru <nama> --bahasa en   (id = Indonesia, en = English)
English aliases: new, check, voice, objects.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "mesin"))
VERBA = {"muncul", "hilang", "jatuh", "tumbuh", "pindah", "putar", "goyang", "detak", "getar", "warna", "tembus",
         "maskot", "label", "angka", "aliran", "belah", "melayang", "rebah", "orbit", "leleh", "kartu"}
ALIAS = dict(new="baru", check="cek", voice="suara", objects="benda")
CONTOH = dict(id=("Tahu nggak? Tulis *fakta* pertamamu di sini!", "Tulis"),
              en=("Did you know? Write your first *fact* here!", "Write"))


def folder(nama):
    return os.path.join(ROOT, "video", nama)


def baca(nama):
    p = os.path.join(folder(nama), "fakta.json")
    if not os.path.exists(p):
        sys.exit("belum ada " + p)
    return json.load(open(p))


def model_ada(model, d):
    return any(os.path.exists(os.path.join(x, model + ".json")) for x in (os.path.join(d, "benda"), os.path.join(ROOT, "benda")))


def cek(nama, diam=False):
    from suara import bersih, token
    data, d = baca(nama), folder(nama)
    salah, saran = [], []
    if data.get("bahasa", "id") not in CONTOH:
        salah.append("bahasa '%s' tidak dikenal (pilih: id, en)" % data["bahasa"])
    benda = data.get("benda", {})
    for n, b in benda.items():
        if not model_ada(b.get("model", n), d):
            salah.append("benda '%s': model '%s' tidak ada" % (n, b.get("model", n)))
    jumlah = 0
    for i, ad in enumerate(data.get("adegan", []), 1):
        kata = [bersih(w) for w, _ in token(ad.get("teks", ""))]
        jumlah += len(kata)
        if not kata:
            salah.append("adegan %d: teks kosong" % i)
        if not ad.get("aksi") and len(kata) > 6:
            saran.append("adegan %d: tidak ada aksi, gambar akan terasa diam" % i)
        for a in ad.get("aksi", []):
            if a.get("apa") not in VERBA:
                salah.append("adegan %d: aksi '%s' tidak dikenal" % (i, a.get("apa")))
                continue
            s = a.get("saat", 0)
            if isinstance(s, str) and bersih(s) not in kata:
                salah.append("adegan %d: kata pemicu '%s' tidak ada di kalimat" % (i, s))
            if a["apa"] not in ("angka", "belah"):
                for x in [a.get("benda"), a.get("dari"), a.get("ke")]:
                    for y in (x if isinstance(x, list) else [x]):
                        if isinstance(y, str) and y.partition("/")[0] not in benda:
                            salah.append("adegan %d: benda '%s' belum didaftarkan" % (i, y))
    if not 45 <= jumlah <= 140:
        saran.append("jumlah kata %d (enaknya 60-100, sekitar 30-45 detik)" % jumlah)
    for x in saran:
        print("saran:", x)
    for x in salah:
        print("SALAH:", x)
    if salah:
        sys.exit(1)
    if not diam:
        print("cek lolos: %d adegan, %d kata" % (len(data["adegan"]), jumlah))
    return data


def cmd_suara(nama):
    import suara
    suara.buat(folder(nama), cek(nama, True))


def cari_blender():
    windows = sorted(glob.glob(r"C:\Program Files\Blender Foundation\*\blender.exe"), reverse=True)
    for p in [os.environ.get("BLENDER"), shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"] + windows:
        if p and os.path.exists(p):
            return p
    sys.exit("Blender belum terpasang")


def render(nama, preview):
    import audio
    import gambar
    d = folder(nama)
    data = cek(nama, True)
    if not os.path.exists(os.path.join(d, "waktu.json")):
        cmd_suara(nama)
    shutil.rmtree(os.path.join(d, "frames"), ignore_errors=True)
    cmd = [cari_blender(), "-b", "-P", os.path.join(ROOT, "mesin", "render.py"), "--", d]
    cmd += ["--lebar", "432", "--fps", "30", "--langkah", "3"] if preview else ["--lebar", "1080", "--fps", "30"]
    log = os.path.join(d, "render.log")
    with open(log, "w") as f:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for baris in p.stdout:
            f.write(baris)
            if re.match(r"(PROGRES|SELESAI)|Traceback|Error", baris):
                print(baris.rstrip(), flush=True)
        p.wait()
    if "SELESAI" not in open(log).read():
        sys.exit("render gagal, lihat " + log)
    info = json.load(open(os.path.join(d, "layar.json")))
    suara_campur = audio.campur(d, info["total"], info["bunyi"])
    hasil = os.path.join(d, "preview.mp4" if preview else "hasil.mp4")
    gambar.gabung(d, data, suara_campur, hasil)
    shutil.rmtree(os.path.join(d, "frames"))
    print("jadi:", hasil)


def cmd_baru(nama, judul, bahasa):
    d = folder(nama)
    os.makedirs(os.path.join(d, "benda"), exist_ok=True)
    p = os.path.join(d, "fakta.json")
    if os.path.exists(p):
        sys.exit("sudah ada: " + p)
    import suara
    teks, pemicu = CONTOH[bahasa]
    contoh = dict(judul=judul or nama, bahasa=bahasa, alas="rumput", suara=suara.SUARA[bahasa],
                  kecepatan=suara.KECEPATAN[bahasa],
                  benda=dict(maskot=dict(model="kubi", pos=[0, -1, 0], awal="sembunyi")),
                  adegan=[dict(teks=teks, fakta=1,
                               kamera=dict(lihat=[0, 0, 1.5], jarak=24, azimuth=0, elevasi=12),
                               aksi=[dict(saat=pemicu, apa="maskot", benda="maskot", gaya="tunjuk")])])
    json.dump(contoh, open(p, "w"), ensure_ascii=False, indent=2)
    print("siap:", p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("perintah", choices=["baru", "cek", "suara", "preview", "final", "benda"] + list(ALIAS))
    ap.add_argument("nama", nargs="?")
    ap.add_argument("--judul", "--title")
    ap.add_argument("--bahasa", "--lang", choices=list(CONTOH), default="id")
    a = ap.parse_args()
    a.perintah = ALIAS.get(a.perintah, a.perintah)
    if a.perintah == "benda":
        for p in sorted(glob.glob(os.path.join(ROOT, "benda", "*.json"))):
            print("%-14s %s" % (os.path.basename(p)[:-5], json.load(open(p)).get("ket", "")))
        return
    if not a.nama:
        sys.exit("sebutkan nama videonya")
    if a.perintah == "baru":
        cmd_baru(a.nama, a.judul, a.bahasa)
    elif a.perintah == "cek":
        cek(a.nama)
    elif a.perintah == "suara":
        cmd_suara(a.nama)
    else:
        render(a.nama, a.perintah == "preview")


if __name__ == "__main__":
    main()
