"""Merakit benda dari JSON (folder benda/) dan pulau kubus. Semua bentuk dibuat sendiri dari bentuk dasar."""
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def linear(hexa):
    h = hexa.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def bahan(hexa, cahaya=0.0, kasar=0.55):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = linear(hexa)
    p.inputs["Roughness"].default_value = kasar
    if cahaya:
        p.inputs["Emission Color"].default_value = linear(hexa)
        p.inputs["Emission Strength"].default_value = cahaya
    return m


def _mesh(bm, halus=False):
    me = bpy.data.meshes.new("g")
    bm.to_mesh(me)
    bm.free()
    if halus:
        for p in me.polygons:
            p.use_smooth = True
    return me


def bola_mesh(r):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r)
    return _mesh(bm, True)


def _objek(nama, me, induk=None):
    o = bpy.data.objects.new(nama, me)
    bpy.context.scene.collection.objects.link(o)
    if induk:
        o.parent = induk
    return o


def kotak(ukuran, bulat=0.08):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(ukuran), verts=bm.verts)
    lebar = min(bulat, min(ukuran) * 0.45)
    if lebar > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=lebar, segments=3, affect="EDGES", profile=0.5)
    return _mesh(bm)


def tabung(ukuran, atas=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.5, radius2=0.5 * atas, depth=1)
    bmesh.ops.scale(bm, vec=Vector(ukuran), verts=bm.verts)
    return _mesh(bm)


def cincin(R, r, n=36, m=10):
    v, f = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(m):
            b = 2 * math.pi * j / m
            v.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    for i in range(n):
        for j in range(m):
            f.append((i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m))
    me = bpy.data.meshes.new("cincin")
    me.from_pydata(v, [], f)
    for p in me.polygons:
        p.use_smooth = True
    return me


def _spline(titik, n):
    """Catmull-Rom melewati semua titik."""
    p = [Vector(t) for t in titik]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    seg = len(p) - 3
    hasil = []
    for i in range(n):
        u = i / (n - 1) * seg
        s = min(seg - 1, int(u))
        t = u - s
        a, b, c, d = p[s], p[s + 1], p[s + 2], p[s + 3]
        hasil.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                            + (3 * b - 3 * c + d - a) * t * t * t))
    return hasil


def rantai(titik, tebal, n=20):
    cu = bpy.data.curves.new("r", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 6
    cu.use_fill_caps = True
    s = cu.splines.new("POLY")
    pts = _spline(titik, n)
    s.points.add(n - 1)
    for i, (pt, v) in enumerate(zip(s.points, pts)):
        u = i / (n - 1)
        pt.co = (*v, 1)
        pt.radius = tebal[0] + (tebal[1] - tebal[0]) * u
    return cu, pts


class Benda:
    def __init__(self, nama):
        self.akar = _objek(nama, None)
        self.bagian, self.engsel, self.rantai, self.semua, self.mat = {}, {}, [], [], {}
        self.tinggi = 1.0
        self.pos, self.skala, self.hadap, self.ada = Vector(), 1.0, 0.0, True
        self._goyang = 0.0

    def bahan(self, nama, hexa, cahaya):
        k = (nama, hexa, cahaya)
        if k not in self.mat:
            self.mat[k] = (bahan(hexa, cahaya), linear(hexa), nama)
        return self.mat[k][0]

    def pasang(self, o, nama, pusat=(0, 0, 0)):
        o["pusat"] = list(pusat)
        self.bagian.setdefault(nama, []).append(o)
        self.semua.append((o, o.scale.copy()))

    def pusat(self, nama):
        o = self.bagian[nama][0]
        return o.matrix_world @ Vector(o["pusat"])

    def _pilih(self, bagian):
        return [m for m in self.mat.values() if bagian is None or m[2] == bagian]

    def awal_frame(self):
        for m, warna, _ in self.mat.values():
            p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = warna
            p.inputs["Alpha"].default_value = 1
            p.inputs["Emission Color"].default_value = warna
            m.surface_render_method = "DITHERED"
        for o, s in self.semua:
            o.scale = s
        for e in self.engsel.values():
            e.rotation_euler = (0, 0, 0)
        for cu, dasar, _, _ in self.rantai:
            for pt, v in zip(cu.splines[0].points, dasar):
                pt.co = (*v, 1)
        self._goyang = 0.0

    def goyang(self, t, kuat):
        for cu, dasar, fase, amp in self.rantai:
            n = len(dasar)
            for i, (pt, v) in enumerate(zip(cu.splines[0].points, dasar)):
                u = i / (n - 1)
                g = amp * kuat * u
                pt.co = (v.x + math.sin(t * 3.1 - u * 4 + fase) * g * 0.6, v.y + math.cos(t * 2.6 - u * 4 + fase) * g * 0.4,
                         v.z + math.sin(t * 3.7 - u * 5 + fase) * g, 1)
        if not self.rantai:
            self._goyang = math.sin(t * 3.3) * 5 * kuat

    def ubah_bagian(self, nama, skala):
        for o in self.bagian.get(nama, []):
            o.scale = o.scale * skala

    def warnai(self, hexa, u, bagian=None):
        baru = linear(hexa)
        for m, warna, _ in self._pilih(bagian):
            c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
            c.default_value = [a + (b - a) * u for a, b in zip(warna, baru)]
            p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Emission Color"].default_value = c.default_value

    def tembus(self, alfa, bagian=None):
        for m, _, _ in self._pilih(bagian):
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alfa
            m.surface_render_method = "BLENDED" if alfa < 0.99 else "DITHERED"

    def gaya(self, gaya, t, dt):
        kanan, kiri = self.engsel.get("tangan_kanan"), self.engsel.get("tangan_kiri")
        kepala = self.engsel.get("kepala")
        u = min(1, dt * 5)
        if gaya == "lambai" and kanan:
            kanan.rotation_euler.y = -(2.5 + 0.35 * math.sin(t * 10)) * u
        elif gaya == "tunjuk" and kanan:
            kanan.rotation_euler.y = -1.75 * u
        elif gaya in ("kaget", "lompat", "senang") and kanan and kiri:
            kanan.rotation_euler.y, kiri.rotation_euler.y = -2.6 * u, 2.6 * u
        if kepala:
            kepala.rotation_euler.y = math.sin(t * 2.4) * 0.06
            kepala.rotation_euler.x = math.sin(t * 1.9) * 0.04

    def terapkan(self, st):
        tampil = st["ada"] and st["muncul"] > 0.01
        s = self.skala * max(0.001, st["muncul"])
        samping = 1 + (1 - st["regang"]) * 0.5 if st["regang"] < 1 else 1
        self.akar.location = st["pos"]
        self.akar.scale = (s * samping, s * samping, s * st["regang"])
        self.akar.rotation_euler = (0, math.radians(st["miring"] + self._goyang), math.radians(self.hadap + st["putar"]))
        for o, _ in self.semua:
            o.hide_render = not tampil


def _baca(model, folder_lokal):
    for d in (folder_lokal, os.path.join(ROOT, "benda")):
        p = os.path.join(d, model + ".json")
        if os.path.exists(p):
            return json.load(open(p))
    raise SystemExit("model '%s' tidak ditemukan di benda/" % model)


def muat(nama, model, folder_lokal, ganti_warna=None):
    spek = _baca(model, folder_lokal)
    b = Benda(nama)
    atas = 0.1
    for p in spek.get("engsel", []):
        e = _objek(nama + "_" + p["nama"], None, b.akar)
        e.location = p["pos"]
        b.engsel[p["nama"]] = e
    bpy.context.view_layer.update()
    for i, p in enumerate(spek["bagian"]):
        ulang = p.get("ulang", 1)
        for k in range(ulang):
            sudut = 2 * math.pi * k / ulang + math.radians(p.get("mulai", 0))
            R = Matrix.Rotation(sudut, 3, "Z")
            nm = p.get("nama", "b%d" % i)
            warna = p.get("warna", "#cccccc")
            if ganti_warna and p.get("ikut_warna"):
                warna = ganti_warna
            mat = b.bahan(nm, warna, p.get("cahaya", 0))
            induk = b.engsel.get(p.get("di"), b.akar)
            asal = induk.location if induk is not b.akar else Vector()
            jenis = p["bentuk"]
            if jenis == "rantai":
                pts = [R @ Vector(t) - asal for t in p["titik"]]
                cu, dasar = rantai(pts, p.get("tebal", [0.3, 0.1]), p.get("jumlah", 24))
                cu.materials.append(mat)
                o = _objek(nm, cu, induk)
                b.rantai.append((cu, dasar, k * 1.7 + i, p.get("goyang", 0.35)))
                b.pasang(o, nm, dasar[len(dasar) // 2])
                atas = max(atas, max(v.z for v in dasar) + asal.z)
                continue
            u = p.get("ukuran", [1, 1, 1])
            if jenis == "kotak":
                me = kotak(u, p.get("bulat", 0.1))
            elif jenis == "bola":
                me = bola_mesh(0.5)
            elif jenis == "silinder":
                me = tabung(u)
            elif jenis == "kerucut":
                me = tabung(u, p.get("atas", 0.0))
            elif jenis == "cincin":
                me = cincin(u[0], u[1])
            else:
                raise SystemExit("bentuk tidak dikenal: " + jenis)
            me.materials.append(mat)
            o = _objek(nm, me, induk)
            posisi = R @ Vector(p.get("pos", (0, 0, 0)))
            o.location = posisi - asal
            rot = [math.radians(a) for a in p.get("rot", (0, 0, 0))]
            o.rotation_euler = (rot[0], rot[1], rot[2] + sudut)
            if jenis == "bola":
                o.scale = u
            b.pasang(o, nm)
            atas = max(atas, posisi.z + (u[2] / 2 if len(u) > 2 else u[1]))
    b.tinggi = spek.get("tinggi", atas)
    return b


ALAS = dict(
    rumput=dict(atas="#67c94b", lapis=[("#8a5a36", 2.2), ("#6e4128", 1.3), ("#7d7f8c", 1.1)], kerikil="#b98a5c"),
    laut=dict(atas="#f0d58c", lapis=[("#d3ae6a", 1.3), ("#4d6a8c", 1.8), ("#35496a", 1.4)], kerikil="#fbe7b4"),
    salju=dict(atas="#f4f8ff", lapis=[("#b9dcf2", 1.6), ("#7f93ad", 1.6), ("#5d6c85", 1.2)], kerikil="#ffffff"),
    pasir=dict(atas="#f2c464", lapis=[("#d99a48", 1.8), ("#b9723a", 1.5), ("#8b5335", 1.1)], kerikil="#f8d98e"),
    otak=dict(atas="#8e72bd", lapis=[("#6f54a0", 1.8), ("#533d82", 1.5), ("#3a2a63", 1.1)], kerikil="#b9a2e0"),
    larang=dict(atas="#f0c49a", lapis=[("#c98558", 1.8), ("#9a5b46", 1.5), ("#6b3b3c", 1.1)], kerikil="#ffe3c4"),
    mimpi=dict(atas="#8d93e0", lapis=[("#6a70be", 1.8), ("#4d5296", 1.5), ("#363a70", 1.1)], kerikil="#c9ccff"),
    cinta=dict(atas="#f3d3c2", lapis=[("#c98f86", 1.8), ("#94606e", 1.5), ("#633e59", 1.1)], kerikil="#ffe9dd"),
    kiwi=dict(atas="#c9e27a", lapis=[("#a9c35a", 1.8), ("#8a6a3e", 1.5), ("#6b4e2e", 1.1)], kerikil="#e6f2a8"),
    sinyal=dict(atas="#58b88f", lapis=[("#3f8f78", 1.8), ("#2d6a66", 1.5), ("#1f4a58", 1.1)], kerikil="#9fe3c4"),
    batu=dict(atas="#8b8799", lapis=[("#66617a", 1.8), ("#4a4560", 1.5), ("#322e47", 1.1)], kerikil="#a8a4b8"),
)


def pulau(jenis, lebar=11.0):
    """Kubus potongan dunia: permukaan di z=0, sisi depan memperlihatkan lapisan."""
    a = ALAS.get(jenis, ALAS["rumput"])
    rng = random.Random(11)
    akar = _objek("pulau", None)
    depan = _objek("pulau_depan", None)       # setengah bagian depan bisa dibelah

    def balok(pos, ukuran, warna, bulat=0.12, induk=None):
        me = kotak(ukuran, bulat)
        me.materials.append(bahan(warna, kasar=0.8))
        o = _objek("p", me, induk or (depan if pos[1] < 0 else akar))
        o.location = pos
        return o

    def lapisan(z, l, tebal, warna):
        for sisi in (-1, 1):
            balok((0, sisi * l / 4, z), (l, l / 2, tebal), warna, 0.05)

    lapisan(-0.2, lebar, 0.4, a["atas"])
    z = -0.4
    for warna, tebal in a["lapis"]:
        lapisan(z - tebal / 2, lebar - 0.12, tebal, warna)
        z -= tebal
    for _ in range(26):                       # kerikil di bidang belahan
        s = rng.uniform(0.16, 0.4)
        balok((rng.uniform(-lebar / 2 + 0.5, lebar / 2 - 0.5), 0.0, rng.uniform(z + 0.4, -0.8)), (s, s * 0.5, s * 0.8),
              a["kerikil"], 0.08, akar)
    for _ in range(46):                       # kerikil di sisi depan dan samping
        u, v = rng.uniform(-lebar / 2 + 0.5, lebar / 2 - 0.5), rng.uniform(z + 0.4, -0.8)
        s = rng.uniform(0.16, 0.42)
        pos = [(u, -lebar / 2 + 0.06, v), (lebar / 2 - 0.06, u, v), (-lebar / 2 + 0.06, u, v)][rng.randrange(3)]
        balok(pos, (s, s, s * 0.8), a["kerikil"], 0.08)
    me = tabung((0.56, 0.56, 0.16))           # tonjolan balok mainan di tepi
    me.materials.append(bahan(a["atas"], kasar=0.7))
    n = 9
    for i in range(n):
        for j in range(n):
            x, y = (i - (n - 1) / 2) * 1.16, (j - (n - 1) / 2) * 1.16
            if max(abs(x), abs(y)) > 3.4:
                o = _objek("s", me, depan if y < 0 else akar)
                o.location = (x, y, 0.08)
    for _ in range(9):                        # pecahan yang melayang di bawah pulau
        s = rng.uniform(0.3, 0.9)
        balok((rng.uniform(-4, 4), rng.uniform(-4, 4), z - rng.uniform(0.8, 2.8)), (s, s, s), a["lapis"][-1][0],
              induk=akar)
    return depan
