"""Dijalankan di dalam Blender: bangun pulau kubus, gerakkan sesuai fakta.json + waktu.json, render per frame.

    blender -b -P mesin/render.py -- <folder_video> --lebar 1080 --fps 30 --langkah 1
Hasil: frames/f00001.png (latar transparan) + layar.json (posisi label & maskot di layar per frame).
"""
import argparse
import json
import math
import os
import random
import re
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "mesin"))
import rakit  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--lebar", type=int, default=1080)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--langkah", type=int, default=1)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
data = json.load(open(os.path.join(A.folder, "fakta.json")))
waktu = json.load(open(os.path.join(A.folder, "waktu.json")))
random.seed(7)

scene = bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- benda ----------
pulau_depan = rakit.pulau(data.get("alas", "rumput"))
if data.get("alas") == "kosong":            # tanpa lantai, untuk gambar sampul
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)
benda = {}
for nama, b in data.get("benda", {}).items():
    o = rakit.muat(nama, b.get("model", nama), os.path.join(A.folder, "benda"), b.get("warna"))
    o.pos = Vector(b.get("pos", (0, 0, 0)))
    o.skala = float(b.get("skala", 1))
    o.hadap = float(b.get("hadap", 0))
    o.ada = b.get("awal", "tampil") == "tampil"
    benda[nama] = o


def titik(x):
    """nama benda, 'benda/bagian', atau [x,y,z] -> posisi dunia"""
    if isinstance(x, (list, tuple)):
        return Vector(x)
    nama, _, bagian = x.partition("/")
    o = benda[nama]
    if bagian:
        return o.pusat(bagian)
    return o.akar.matrix_world @ Vector((0, 0, o.tinggi * 0.5))


def bersih(s):
    return re.sub(r"[^0-9a-z]", "", s.lower())


def saat(kal, aksi):
    s = aksi.get("saat", 0)
    tunda = float(aksi.get("tunda", 0))
    if isinstance(s, (int, float)):
        return kal["mulai"] + float(s) * kal["lama"] + tunda
    for k in kal["kata"]:
        if bersih(k["kata"]) == bersih(s):
            return k["a"] + tunda
    raise SystemExit("kata '%s' tidak ada di kalimat" % s)


# ---------- jadwal aksi & kamera ----------
AKSI, KAMERA, BUNYI = [], [], []
SFX_OTOMATIS = dict(muncul="pop", jatuh="jatuh", label="ding", angka="kilau", aliran="blub", pindah="wus",
                    detak="detak", henti="henti", cahaya="kilau", tembus="wus", maskot="pop", belah="wus", kartu="pop")
kam = dict(lihat=[0, 0, 0], jarak=42, azimuth=20, elevasi=22)
for i, (ad, kal) in enumerate(zip(data["adegan"], waktu["kalimat"])):
    awal = 0.0 if i == 0 else kal["mulai"] - 0.12
    kam = dict(kam, **ad.get("kamera", {}))
    KAMERA.append((awal, dict(kam)))
    if i:
        BUNYI.append((max(0, awal - 0.1), "wus"))
    for ak in ad.get("aksi", []):
        t = saat(kal, ak)
        akhir = t + float(ak["lama"]) if "lama" in ak else None
        AKSI.append(dict(ak, t=t, akhir=akhir, kalimat=i, selesai_kalimat=kal["mulai"] + kal["lama"] + 0.16))
        bunyi = ak.get("bunyi", SFX_OTOMATIS.get(ak["apa"]))
        if bunyi:
            BUNYI.append((t, bunyi))
AKSI.sort(key=lambda a: a["t"])
TOTAL = waktu["total"]


def halus(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def lentur(x):
    """pop dengan sedikit lewat lalu kembali"""
    x = min(1, max(0, x))
    c = 2.2
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def kamera_pada(t):
    idx = max(i for i, (a, _) in enumerate(KAMERA) if a <= t + 1e-6)
    a, k = KAMERA[idx]
    if idx == 0:
        dari = dict(k, jarak=k["jarak"] * 1.5, azimuth=k["azimuth"] - 45)
        lama = 1.1
    else:
        dari, lama = KAMERA[idx - 1][1], 0.75
    u = halus((t - a) / lama)

    def v(x):
        return titik(x["lihat"])
    lihat = v(dari).lerp(v(k), u)
    jarak = dari["jarak"] + (k["jarak"] - dari["jarak"]) * u
    az = dari["azimuth"] + (k["azimuth"] - dari["azimuth"]) * u
    el = dari["elevasi"] + (k["elevasi"] - dari["elevasi"]) * u
    geser = t - a                                  # kamera tidak pernah diam
    az += geser * float(k.get("putar", 2.2))
    jarak *= 1 - min(0.1, geser * 0.022)
    return lihat, jarak, az, el


# ---------- kamera, lampu ----------
cam_data = bpy.data.cameras.new("kam")
cam_data.lens = 60
cam_data.sensor_fit = "VERTICAL"
cam_data.sensor_height = 36
cam = bpy.data.objects.new("kam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
for nama, rot, kuat, warna, sudut in (("matahari", (48, 8, -32), 3.2, (1, .95, .86), 9),
                                      ("isi", (65, 0, 55), 0.9, (.75, .85, 1), 40)):
    L = bpy.data.lights.new(nama, "SUN")
    L.energy, L.color, L.angle = kuat, warna, math.radians(sudut)
    L.use_shadow = nama == "matahari"
    o = bpy.data.objects.new(nama, L)
    o.rotation_euler = [math.radians(r) for r in rot]
    scene.collection.objects.link(o)
w = bpy.data.worlds.new("w")
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.74, 1.0, 1)
bg.inputs[1].default_value = 0.55
scene.world = w

r = scene.render
r.engine = "BLENDER_EEVEE"
r.resolution_x, r.resolution_y = A.lebar, A.lebar * 16 // 9
r.film_transparent = True
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
r.image_settings.compression = 15
scene.view_settings.view_transform = "Standard"
try:
    scene.eevee.taa_render_samples = 24 if A.lebar >= 1000 else 8
except AttributeError:
    pass


# ---------- partikel aliran ----------
def buat_butir(warna, n=26):
    mesh = rakit.bola_mesh(0.5)
    mat = rakit.bahan(warna, cahaya=2.5)
    hasil = []
    for _ in range(n):
        o = bpy.data.objects.new("butir", mesh.copy())
        o.data.materials.clear()
        o.data.materials.append(mat)
        scene.collection.objects.link(o)
        hasil.append((o, random.random(), Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))))
    return hasil


ALIRAN = [(a, buat_butir(a.get("warna", "#7ef9ff"))) for a in AKSI if a["apa"] == "aliran"]


# ---------- keadaan per frame ----------
def terapkan(t):
    for o in benda.values():
        o.awal_frame()
    status = {n: dict(pos=o.pos.copy(), skala=o.skala, putar=0.0, ada=o.ada, muncul=1.0, regang=1.0, miring=0.0)
              for n, o in benda.items()}
    efek = []
    pulau_depan.location = (0, 0, 0)
    for o in pulau_depan.children:
        o.hide_render = False
    for ak in AKSI:
        if ak["t"] > t:
            break
        dt = t - ak["t"]
        apa = ak["apa"]
        n = ak.get("benda", "").partition("/")[0]
        bagian = ak.get("benda", "").partition("/")[2]
        st = status.get(n)
        o = benda.get(n)
        hidup = ak["akhir"] is None or t <= ak["akhir"]
        lama = float(ak.get("lama", 0.6))
        if apa == "belah" and hidup:
            u = halus(dt / float(ak.get("cepat", 0.8)))
            if ak["akhir"] is not None:
                u *= halus((ak["akhir"] - t) / 0.5)
            pulau_depan.location = (0, -7 * u, -9 * u)
            for p in pulau_depan.children:
                p.hide_render = u > 0.98
        if apa == "muncul":
            st["ada"], st["muncul"] = True, lentur(dt / float(ak.get("cepat", 0.45)))
        elif apa == "hilang":
            st["muncul"] = 1 - halus(dt / 0.3)
            st["ada"] = dt < 0.3
        elif apa == "jatuh":
            u = min(1, dt / 0.5)
            st["ada"] = True
            st["pos"].z += float(ak.get("dari", 8)) * (1 - u * u)
            if u >= 1:
                p = max(0, 1 - (dt - 0.5) / 0.35)
                st["regang"] = 1 - 0.3 * p * abs(math.cos((dt - 0.5) * 14))
        elif apa == "tumbuh":
            st["ada"] = True
            st["regang"] = max(0.02, halus(dt / float(ak.get("cepat", 1.6))))
            st["muncul"] = 0.35 + 0.65 * halus(dt / float(ak.get("cepat", 1.6)))
        elif apa == "pindah":
            u = halus(dt / float(ak.get("cepat", 1.0)))
            st["pos"] = st["pos"].lerp(Vector(ak["ke"]), u)
            st["miring"] = math.sin(u * math.pi) * float(ak.get("miring", 14))
        elif apa == "putar":
            st["putar"] += 360 * halus(dt / float(ak.get("cepat", 1.0))) * float(ak.get("kali", 1))
        elif apa == "goyang" and hidup:
            o.goyang(t, float(ak.get("kuat", 1)) * min(1, dt * 3))
        elif apa == "detak" and hidup:
            d = (t * float(ak.get("tempo", 1.5))) % 1
            denyut = math.exp(-((d - 0.08) / 0.07) ** 2) + 0.6 * math.exp(-((d - 0.32) / 0.07) ** 2)
            if bagian:
                o.ubah_bagian(bagian, skala=1 + 0.28 * denyut)
            else:
                st["muncul"] *= 1 + 0.28 * denyut
        elif apa == "getar" and hidup:
            st["pos"] += Vector((math.sin(t * 61), math.cos(t * 53), 0)) * 0.08
        elif apa == "warna" and hidup:
            o.warnai(ak["jadi"], halus(dt / 0.4), bagian or None)
        elif apa == "tembus" and hidup:
            sisa = 1 if ak["akhir"] is None else min(1, (ak["akhir"] - t) / 0.4)
            o.tembus(1 - (1 - float(ak.get("alfa", 0.3))) * halus(dt / 0.5) * sisa, bagian or None)
        elif apa == "melayang" and hidup:
            st["pos"].z += math.sin(t * 1.7 + st["pos"].x) * float(ak.get("kuat", 0.16))
        elif apa == "rebah":
            st["miring"] = float(ak.get("derajat", 90)) * halus(dt / float(ak.get("cepat", 1.2)))
        elif apa == "orbit" and hidup:
            pusat = Vector(ak["pusat"])
            sudut = 2 * math.pi * dt / float(ak.get("periode", 6))
            r = st["pos"] - pusat
            st["pos"] = pusat + Vector((r.x * math.cos(sudut) - r.y * math.sin(sudut),
                                        r.x * math.sin(sudut) + r.y * math.cos(sudut), r.z))
        elif apa == "leleh":
            st["regang"] = 1 - 0.82 * halus(dt / float(ak.get("cepat", 1.8)))
        elif apa == "maskot":
            gaya = ak.get("gaya", "lambai")
            st["ada"] = True
            st["muncul"] = lentur(dt / 0.45)
            o.gaya(gaya, t, dt)
            if gaya == "lompat":
                st["pos"].z += abs(math.sin(dt * 6)) * 0.9
    for n, o in benda.items():
        st = status[n]
        o.terapkan(st)
    bpy.context.view_layer.update()

    lihat, jarak, az, el = kamera_pada(t)
    a, e = math.radians(az), math.radians(el)
    arah = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = lihat + arah * jarak
    cam.rotation_euler = (-arah).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()

    for ak, butir in ALIRAN:
        dt = t - ak["t"]
        akhir = ak["akhir"] or ak["selesai_kalimat"] + 0.6
        aktif = 0 <= dt and t <= akhir
        ke = ak["ke"] if isinstance(ak["ke"], list) and isinstance(ak["ke"][0], (list, str)) else [ak["ke"]]
        for j, (o, fase, acak) in enumerate(butir):
            o.hide_render = not aktif
            if not aktif:
                continue
            u = (dt * float(ak.get("laju", 0.9)) + fase) % 1
            p0, p1 = titik(ak["dari"]), titik(ke[j % len(ke)])
            p = p0.lerp(p1, u) + acak * 0.35 * math.sin(u * math.pi)
            p.z += math.sin(u * math.pi) * float(ak.get("lengkung", 0.8))
            o.location = p
            o.scale = (1,) * 3
            o.scale *= float(ak.get("ukuran", 0.32)) * math.sin(u * math.pi) * min(1, dt * 4)

    for ak in AKSI:
        dt = t - ak["t"]
        akhir = ak["akhir"] or ak["selesai_kalimat"]
        if ak["apa"] == "kartu" and 0 <= dt and t < akhir:
            efek.append(dict(jenis="kartu", kotak=ak["kotak"], isi=ak["isi"], diam=ak.get("diam", False),
                             sambung=ak.get("sambung", False), umur=round(dt, 3), sisa=round(akhir - t, 3)))
        if ak["apa"] in ("label", "angka") and 0 <= dt and t <= akhir:
            e = dict(jenis=ak["apa"], tulisan=ak["tulisan"], umur=round(dt, 3), sisa=round(akhir - t, 3))
            if ak["apa"] == "label":
                p = world_to_camera_view(scene, cam, titik(ak["benda"]))
                e.update(x=p.x, y=1 - p.y, dx=ak.get("geser", [0, -0.09])[0], dy=ak.get("geser", [0, -0.09])[1])
            else:
                e.update(warna=ak.get("warna", "#ffe14d"), y=ak.get("y", 0.2), px=ak.get("px", 250))
            efek.append(e)
    return efek


os.makedirs(os.path.join(A.folder, "frames"), exist_ok=True)
layar = {}
n_frame = int(math.ceil(TOTAL * A.fps))
urut = 0
for f in range(0, n_frame, A.langkah):
    t = f / A.fps
    layar[urut] = dict(t=round(t, 4), efek=terapkan(t))
    r.filepath = os.path.join(A.folder, "frames", "f%05d.png" % urut)
    bpy.ops.render.render(write_still=True)
    if urut % 50 == 0:
        print("PROGRES %d/%d" % (f, n_frame), flush=True)
    urut += 1
json.dump(dict(layar=layar, bunyi=BUNYI, total=TOTAL, fps=A.fps / A.langkah),
          open(os.path.join(A.folder, "layar.json"), "w"))
print("SELESAI %d frame" % urut)
