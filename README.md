# FactCube Skills

**English** | [Bahasa Indonesia](README.id.md)

**Make vertical "fun fact" videos just by chatting with AI.** An AI skill plus a free video maker, in English or
Indonesian (the Indonesian name is *Kubus Fakta*, "fact cube").

<p align="center"><img src="docs/demo.gif" width="300" alt="An octopus on a floating cube island, with captions"></p>

Each fact is acted out on a **floating cube island** in a toy-block style, hosted by **Kubi**, a character with round glasses.
Blender draws the pictures, Python does the rest, and it all runs on your own computer. Only the narrator voice uses
Microsoft's free service (`edge-tts`): it needs internet, and the narration text is sent there.

## Gallery

Real frames from videos made with it:

![Octopus hearts, the Sun's mass, a color test, a shaky bridge, an ant farm, a space signal, a kiwi, a forbidden button](docs/galeri.jpg)

And in English:

![English version: captions, FACT badge, labels and the mascot](docs/english.jpg)

## The AI skill

The skill is in [`.claude/skills/factcube/SKILL.md`](.claude/skills/factcube/SKILL.md). It teaches the AI the whole
job: pick a topic, check the facts, write the script, make the voice, look at the preview, fix it and render.

- **Claude Code:** open this folder and the skill is picked up by itself. `python3 pasang.py` also installs it for
  every folder.
- **Other AI coding agents:** point them to [`AGENTS.md`](AGENTS.md).

| you type | you get |
|---|---|
| "make a fun fact video about bees" | a checked, narrated, rendered MP4 |
| "why do cats purr? make it a 1-minute video" | the same, at the length you ask |
| "bikin video fakta unik tentang gurita" | the Indonesian version |
| "give me 3 fact video ideas" | three topics to pick from |

## What you need

| program | for |
|---|---|
| [Python](https://www.python.org/downloads/) 3.9 or newer | running the maker |
| [Blender](https://www.blender.org/download/) (tested with 5.3) | drawing |
| [FFmpeg](https://ffmpeg.org/download.html) | joining pictures and sound |
| [Claude Code](https://claude.com/claude-code) (optional) | making videos just by chatting |

## Install

1. Get the folder: `git clone https://github.com/zidniryi/factcube-skills.git`, or click **Code > Download ZIP** on the
   GitHub page and unzip it. Put it somewhere you won't move it from.
2. Open a terminal in that folder and run:

```bash
python3 pasang.py
```

On Windows: `python pasang.py`. It creates `.venv`, installs the Python packages, checks Blender and FFmpeg, and
installs the `factcube` Claude Code skill. If you move the folder, run it again with `--timpa-skill`.

## How to use it

### With Claude Code (easiest)

Open Claude Code (from any folder) and type, for example:

- "make a fun fact video about bees"
- "make a kubus fakta video about Mars in Indonesian"
- "give me 3 fact video ideas"

Claude checks the facts, writes the script, makes the voice, shows a preview and renders. Your job: listen to the
voice and watch the result.

### By hand

```bash
./kubus new bees --title "Bee facts" --lang en
./kubus check bees
./kubus voice bees
./kubus preview bees
./kubus final bees
./kubus objects
```

On Windows type `.\kubus` instead of `./kubus`. After `new`, fill in `video/<name>/fakta.json` (format below) before
going on. The finished video is `video/<name>/hasil.mp4` (1080x1920).

Try a ready-made example first: `./kubus preview octopus` (English) or `./kubus preview gurita` (Indonesian), then
open `preview.mp4` in that video's folder.

## `fakta.json`

The field and action names are Indonesian words; keep them exactly as written.

```json
{
  "bahasa": "en",
  "alas": "laut",
  "suara": "en-US-AndrewNeural",
  "kecepatan": 1.08,
  "benda": {
    "gurita": {"model": "gurita", "pos": [0, 0, 0]},
    "utama": {"model": "jantung", "pos": [0, -0.5, 3.05], "skala": 0.9, "awal": "sembunyi"}
  },
  "adegan": [
    {
      "teks": "An octopus has *three hearts!*",
      "fakta": 1,
      "kamera": {"lihat": [0, 0, 1.3], "jarak": 27, "azimuth": -8, "elevasi": 14},
      "aksi": [{"saat": "hearts", "apa": "muncul", "benda": "utama"}]
    }
  ]
}
```

| field | meaning |
|---|---|
| `bahasa` | `id` (default) or `en`: narrator voice and the `FAKTA` / `FACT` badge |
| `alas` | the island: `rumput` grass, `laut` sea, `salju` snow, `pasir` sand, `batu` rock |
| `suara`, `kecepatan` | edge-tts voice (`en-US-AndrewNeural`, `en-US-AvaNeural`, ...) and speed, 1 = normal |
| `benda` | the objects: `model`, `pos` [x, y, z], `skala` size, `awal: "sembunyi"` to start hidden |
| `adegan` | the scenes, one sentence each |
| `teks` | the narration; words between `*stars*` are highlighted |
| `fakta` | number shown on the badge (optional) |
| `kamera` | `lihat` look at (object or [x,y,z]), `jarak` distance 15-40, `azimuth` turn, `elevasi` height |
| `aksi` | actions; `saat` is a word of that sentence or 0-1, `tunda` adds seconds, `lama` limits how long |

The island is 11 x 11, its top is at `z = 0`, and its front faces negative `y`.

### Actions (`apa`)

| action | settings | what happens |
|---|---|---|
| `muncul` / `hilang` | `benda` | pops in / out |
| `jatuh` | `benda`, `dari` | falls from above and bounces |
| `tumbuh` | `benda`, `cepat` | grows out of the ground |
| `pindah` | `benda`, `ke`, `cepat`, `miring` | moves to a new spot |
| `putar` / `getar` / `goyang` | `benda`, `kuat` | spins, shakes, wiggles |
| `detak` | `benda`, `tempo` | beats |
| `warna` | `benda` or `benda/part`, `jadi` | changes color |
| `tembus` | `benda/part`, `alfa` | see-through (`alfa` 1 = solid again) |
| `label` | `benda`, `tulisan`, `geser` | name tag with a pointer line |
| `angka` | `tulisan`, `warna`, `y` | big number or word |
| `aliran` | `dari`, `ke` (list allowed), `warna` | flowing dots |
| `belah` | | splits the island to show inside (objects near `y` -0.6, negative `z`) |
| `melayang` | `benda`, `kuat` | floats up and down |
| `rebah` | `benda`, `derajat`, `cepat` | tilts over |
| `orbit` | `benda`, `pusat`, `periode` | circles a point |
| `leleh` | `benda`, `cepat` | melts flat |
| `kartu` | `kotak`, `isi` | still 2D board with text, dots or chat bubbles |
| `maskot` | `benda`, `gaya`: `lambai`, `tunjuk`, `kaget`, `lompat` | Kubi waves, points, gasps, jumps |

## Making a new object

One JSON file in `benda/` (or `video/<name>/benda/`), no programming:

```json
{"ket": "apple", "bagian": [
  {"bentuk": "bola", "pos": [0, 0, 0.6], "ukuran": [1.2, 1.2, 1.1], "warna": "#e8243c", "ikut_warna": true},
  {"bentuk": "rantai", "titik": [[0, 0, 1.1], [0.1, 0, 1.45]], "tebal": [0.07, 0.05], "warna": "#6b4226"}
]}
```

Shapes: `kotak` box, `bola` ball, `silinder` cylinder, `kerucut` cone, `cincin` ring, `rantai` bendy tube.
`ulang: 8` repeats a part in a circle. `nama` names a group so it can be colored or made see-through on its own.

## A good recipe (25-60 seconds)

1. **Hook** (2-3 s): "Did you know? ..." with something big moving in the first second.
2. **4-6 facts**, one short sentence per picture, each one visible on screen.
3. Put the biggest surprise in the middle, not only at the end.
4. **Ending:** Kubi waves, "Follow for more fun facts!"

Check every fact against a reliable source first and note it in the video folder's `sumber.md`.

## If something goes wrong

| message | what to do |
|---|---|
| `Python belum siap` / Python is not set up | run `python3 pasang.py` |
| `Blender belum terpasang` (Blender not installed) | install Blender, or set `BLENDER` to its location |
| `ffmpeg` not found | install FFmpeg, then open a new terminal |
| `suara gagal` (voice failed) | check your internet; it retries by itself, then try again |
| `render gagal` (render failed) | read `video/<name>/render.log` |

## Style and licenses

The format (cutaway-style 3D explainer, labels, word-by-word captions, follow call) was learned from short
explainer videos on Instagram. The characters, models, islands, music and sound effects were made from scratch.
Font: Fredoka (SIL Open Font License 1.1).

## License

[MIT](LICENSE): free to use, change, share and sell, as long as the copyright notice stays. The Fredoka font in
`aset/` keeps its own license (SIL Open Font License 1.1).
