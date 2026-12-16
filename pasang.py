#!/usr/bin/env python3
"""Pemasang Kubus Fakta / Kubus Fakta installer.

    python3 pasang.py                  pasang semua / install everything
    python3 pasang.py --tanpa-pip      lewati paket Python / skip the Python packages
    python3 pasang.py --timpa-skill    ganti skill Claude Code yang sudah ada / replace an existing skill
"""
import argparse
import os
import shutil
import subprocess
import sys
import venv

ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tanpa-pip", action="store_true")
    ap.add_argument("--timpa-skill", action="store_true")
    a = ap.parse_args()
    if sys.version_info < (3, 9):
        sys.exit("Butuh Python 3.9 ke atas / Python 3.9 or newer is required")
    kurang = []

    if not a.tanpa_pip:
        d = os.path.join(ROOT, ".venv")
        py = os.path.join(d, "Scripts", "python.exe") if os.name == "nt" else os.path.join(d, "bin", "python")
        if not os.path.exists(py):
            print("Membuat / creating .venv ...")
            venv.create(d, with_pip=True)
        print("Memasang paket Python / installing Python packages ...")
        subprocess.run([py, "-m", "pip", "install", "-q", "-r", os.path.join(ROOT, "requirements.txt")], check=True)

    if not shutil.which("ffmpeg"):
        kurang.append("FFmpeg  -  macOS: brew install ffmpeg | Windows: winget install ffmpeg | "
                      "Linux: sudo apt install ffmpeg")
    sys.path.insert(0, ROOT)
    import kubus
    try:
        print("Blender:", kubus.cari_blender())
    except SystemExit:
        kurang.append("Blender  -  https://www.blender.org/download/ (atau isi / or set BLENDER=/path/to/blender)")

    tujuan = os.path.join(os.path.expanduser("~"), ".claude", "skills", "factcube", "SKILL.md")
    if os.path.exists(tujuan) and not a.timpa_skill:
        print("Skill sudah ada, tidak diubah / skill already exists, left as is:", tujuan)
    else:
        with open(os.path.join(ROOT, ".claude", "skills", "factcube", "SKILL.md"), encoding="utf-8") as f:
            judul = "# FactCube (Kubus Fakta)\n"
            isi = f.read().replace(judul, judul + "\nInstalled engine folder: `%s`\n" % ROOT)
        os.makedirs(os.path.dirname(tujuan), exist_ok=True)
        with open(tujuan, "w", encoding="utf-8") as f:
            f.write(isi)
        print("Skill Claude Code terpasang / installed:", tujuan)

    if kurang:
        print("\nBelum ada / still missing:")
        for x in kurang:
            print("  -", x)
        sys.exit(1)
    print("\nSiap! / Ready!")


if __name__ == "__main__":
    main()
