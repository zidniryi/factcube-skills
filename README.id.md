# FactCube Skills (Kubus Fakta)

[English](README.md) | **Bahasa Indonesia**

**Bikin video vertikal "fakta unik" cukup dengan ngobrol sama AI.** Isinya skill AI dan mesin video gratis, dalam
Bahasa Indonesia atau Inggris.

<p align="center"><img src="docs/demo.gif" width="300" alt="Gurita di pulau kubus melayang, dengan caption"></p>

Setiap fakta diperagakan di atas
**pulau kubus melayang** bergaya balok mainan, dipandu **Kubi**, karakter berkacamata bulat. Gambar oleh Blender,
sisanya Python, semuanya jalan di komputer sendiri. Hanya suara narator yang memakai layanan gratis Microsoft
(`edge-tts`): butuh internet, dan teks narasinya dikirim ke sana.

## Contoh hasil

Cuplikan asli dari video yang dibuat dengan mesin ini:

![Jantung gurita, massa Matahari, tes warna, jembatan goyang, kebun semut, sinyal antariksa, kiwi, tombol terlarang](docs/galeri.jpg)

Versi bahasa Inggris:

![Versi Inggris: caption, lencana FACT, label, dan maskot](docs/english.jpg)

## Skill AI

Skill-nya ada di [`.claude/skills/factcube/SKILL.md`](.claude/skills/factcube/SKILL.md). Di situ AI diajari seluruh
kerjanya: pilih topik, cek fakta, tulis naskah, buat suara, lihat preview, perbaiki, lalu render.

- **Claude Code:** buka folder ini, skill-nya langsung terbaca. `python3 pasang.py` juga memasangnya untuk semua
  folder.
- **AI coding lain:** arahkan ke [`AGENTS.md`](AGENTS.md).

## Yang dibutuhkan

| program | untuk |
|---|---|
| [Python](https://www.python.org/downloads/) 3.9 ke atas | menjalankan mesin |
| [Blender](https://www.blender.org/download/) (diuji dengan 5.3) | menggambar |
| [FFmpeg](https://ffmpeg.org/download.html) | menggabung gambar dan suara |
| [Claude Code](https://claude.com/claude-code) (opsional) | membuat video cukup dengan ngobrol |

## Pemasangan

1. Ambil foldernya: `git clone https://github.com/zidniryi/factcube-skills.git`, atau klik **Code > Download ZIP** di
   halaman GitHub lalu ekstrak. Taruh di tempat yang tidak akan dipindah-pindah.
2. Buka terminal di folder itu, lalu jalankan:

```bash
python3 pasang.py
```

Di Windows: `python pasang.py`. Pemasang membuat `.venv`, memasang paket Python, mengecek Blender dan FFmpeg, dan
memasang skill Claude Code `factcube`. Kalau folder dipindah, jalankan lagi dengan `--timpa-skill`.

## Cara pakai

### Dengan Claude Code (paling gampang)

Buka Claude Code (boleh dari folder mana saja), lalu ketik misalnya:

- "bikin video fakta unik tentang lebah"
- "bikin kubus fakta bahasa inggris tentang planet Mars"
- "kasih 3 ide video fakta unik"

Claude akan mengecek faktanya, menulis naskah, membuat suara, menampilkan preview, lalu merender. Tugasmu:
dengarkan suaranya dan lihat hasilnya.

### Manual

```bash
./kubus baru lebah --judul "Fakta lebah"
./kubus baru bees --title "Bee facts" --lang en
./kubus cek lebah
./kubus suara lebah
./kubus preview lebah
./kubus final lebah
./kubus benda
```

Di Windows tulis `.\kubus` sebagai ganti `./kubus`. Sesudah `baru`, isi `video/<nama>/fakta.json` (format di bawah)
sebelum lanjut. Hasil akhir: `video/<nama>/hasil.mp4` (1080x1920).

Coba dulu contoh yang sudah ada: `./kubus preview gurita` (Indonesia) atau `./kubus preview octopus` (Inggris),
lalu buka `preview.mp4` di folder videonya.

## Ciri khas

| jurus | yang terlihat |
|---|---|
| Pulau kubus | satu dunia kecil per topik: `rumput`, `laut`, `salju`, `pasir`, `batu` |
| Belah kubus (`belah`) | separuh depan pulau bergeser, isi bawah tanah kelihatan |
| Tembus pandang (`tembus`) | badan jadi bening, organ di dalam terlihat |
| Lencana `FAKTA 2/6` | penonton tahu masih ada fakta berikutnya |
| Aksi pas dengan kata | setiap gerakan dipicu oleh kata yang sedang diucapkan |
| Caption per kata | 1-3 kata, kata penting disorot warna toska |

## Format `fakta.json`

```json
{
  "bahasa": "id",
  "alas": "laut",
  "suara": "id-ID-ArdiNeural",
  "kecepatan": 1.14,
  "benda": {
    "gurita": {"model": "gurita", "pos": [0, 0, 0]},
    "utama": {"model": "jantung", "pos": [0, -0.5, 3.05], "skala": 0.9, "awal": "sembunyi"}
  },
  "adegan": [
    {
      "teks": "Gurita punya *tiga jantung!*",
      "fakta": 1,
      "kamera": {"lihat": [0, 0, 1.3], "jarak": 27, "azimuth": -8, "elevasi": 14},
      "aksi": [{"saat": "jantung", "apa": "muncul", "benda": "utama"}]
    }
  ]
}
```

- `bahasa`: `id` (bawaan) atau `en`. Menentukan suara narator dan lencana `FAKTA` / `FACT`.
- `suara`: nama suara edge-tts, misalnya `id-ID-ArdiNeural`, `id-ID-GadisNeural`, `en-US-AndrewNeural`,
  `en-US-AvaNeural`. `kecepatan` 1 = normal.
- `teks`: satu kalimat narasi. Kata di antara `*bintang*` disorot.
- `fakta`: nomor untuk lencana (opsional).
- `kamera`: `lihat` = nama benda atau `[x,y,z]`; `jarak` 15 (dekat) sampai 40 (seluruh pulau); `azimuth` memutar
  keliling; `elevasi` tinggi pandang. Yang tidak ditulis ikut adegan sebelumnya.
- Pulau berukuran 11 x 11, permukaannya di `z = 0`, sisi depan ke arah `y` negatif.
- `saat`: kata di kalimat itu, atau angka 0-1 (posisi dalam kalimat). `tunda` menambah detik, `lama` membatasi durasi.

### Aksi (`apa`)

| aksi | isian | arti |
|---|---|---|
| `muncul` / `hilang` | `benda` | pop masuk / keluar |
| `jatuh` | `benda`, `dari` | jatuh dari atas lalu memantul |
| `tumbuh` | `benda`, `cepat` | tumbuh dari tanah |
| `pindah` | `benda`, `ke`, `cepat`, `miring` | bergerak ke titik baru |
| `putar` / `getar` / `goyang` | `benda`, `kuat` | berputar, gemetar, bergoyang (lengan, sulur) |
| `detak` | `benda`, `tempo` | berdenyut |
| `warna` | `benda` atau `benda/bagian`, `jadi` | ganti warna |
| `tembus` | `benda/bagian`, `alfa` | tembus pandang (`alfa` 1 = padat lagi) |
| `label` | `benda`, `tulisan`, `geser` | papan nama dengan garis penunjuk |
| `angka` | `tulisan`, `warna`, `y` | angka atau kata besar |
| `aliran` | `dari`, `ke` (boleh daftar), `warna` | butiran mengalir |
| `belah` | | pulau terbelah, perlihatkan bagian dalam (benda di `y` sekitar -0.6, `z` negatif) |
| `melayang` | `benda`, `kuat` | naik turun pelan |
| `rebah` | `benda`, `derajat`, `cepat` | miring ke samping |
| `orbit` | `benda`, `pusat`, `periode` | mengitari sebuah titik |
| `leleh` | `benda`, `cepat` | gepeng meleleh |
| `kartu` | `kotak`, `isi` | papan 2D diam berisi tulisan/titik/balon chat (untuk tes dan cerita) |
| `maskot` | `benda`, `gaya`: `lambai`, `tunjuk`, `kaget`, `lompat` | gerak Kubi |

## Membuat benda baru

Satu berkas JSON di `benda/` (atau `video/<nama>/benda/`), tanpa menulis program:

```json
{"ket": "apel", "bagian": [
  {"bentuk": "bola", "pos": [0, 0, 0.6], "ukuran": [1.2, 1.2, 1.1], "warna": "#e8243c", "ikut_warna": true},
  {"bentuk": "rantai", "titik": [[0, 0, 1.1], [0.1, 0, 1.45]], "tebal": [0.07, 0.05], "warna": "#6b4226"}
]}
```

Bentuk: `kotak`, `bola`, `silinder`, `kerucut`, `cincin`, `rantai` (tabung lentur: lengan, akar, ekor).
`ulang: 8` menyalin bagian melingkar. `nama` mengelompokkan bagian supaya bisa diwarnai atau ditembuskan sendiri.

## Resep video (sekitar 25-45 detik)

1. **Hook** (2-3 detik): "Tahu nggak? ..." + angka atau benda besar bergerak di detik pertama.
2. **4-6 fakta**, satu kalimat pendek per gambar. Tiap kalimat harus kelihatan di layar.
3. **Kejutan** paling kuat di tengah, bukan di akhir saja.
4. **Penutup**: Kubi melambai, "Follow buat fakta unik lainnya!"

**Wajib:** cek setiap fakta ke sumber terpercaya sebelum dibuat, dan catat sumbernya di `sumber.md` folder video.

## Kalau ada masalah

| pesan | yang dilakukan |
|---|---|
| `Python belum siap` | jalankan `python3 pasang.py` |
| `Blender belum terpasang` | pasang Blender, atau isi variabel `BLENDER` dengan lokasi programnya |
| `ffmpeg` tidak ditemukan | pasang FFmpeg, lalu buka terminal baru |
| `suara gagal` | cek internet; mesin sudah mengulang otomatis, coba jalankan lagi |
| `render gagal` | lihat `video/<nama>/render.log` |

## Asal gaya dan lisensi

Formatnya (penjelasan 3D bergaya irisan, label, caption per kata, ajakan follow) dipelajari dari video penjelasan
pendek di Instagram. Karakter, model, pulau, musik, dan efek suara dibuat sendiri dari nol. Font: Fredoka (lisensi
SIL Open Font License 1.1).

## Lisensi

[MIT](LICENSE): bebas dipakai, diubah, dibagikan, dan dijual, asal catatan hak ciptanya tetap dicantumkan. Font
Fredoka di `aset/` tetap memakai lisensinya sendiri (SIL Open Font License 1.1).
