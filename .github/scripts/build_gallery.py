"""Builds the site from the art/ folder.

Each folder inside art/ is an album. Optional text files add titles:

  site.txt                  Title / Description for the whole site
  art/<album>/album.txt     Title / Description / Cover / Order for an album
  art/<album>/<image>.txt   Title / Description / Artist / Date for one image

The script scans those folders, writes gallery.json, and copies the site
into an output folder that GitHub Pages serves. It also catches common
upload mistakes and explains them in plain English.

  python3 .github/scripts/build_gallery.py            # check only
  python3 .github/scripts/build_gallery.py --out _site # check and build
"""
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "art"
IMAGE_EXT = {".png", ".gif", ".webp"}
BLURRY_EXT = {".jpg", ".jpeg"}
WARN_MB, MAX_MB = 25, 50
KEYS = {"title", "description", "cover", "order", "artist", "date"}
IN_ACTIONS = "GITHUB_ACTIONS" in os.environ

warnings, errors = [], []


def warn(msg):
    warnings.append(msg)


def error(msg):
    errors.append(msg)


def read_info(path):
    """Read a simple text file of 'Key: value' lines.

    Lines that don't start with a known key continue the previous value, so a
    description can run over several lines. A file with no known keys at all
    is read as: first line = title, the rest = description.
    """
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    info, last = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"^([A-Za-z]+)\s*:\s*(.*)$", line)
        if m and m.group(1).lower() in KEYS:
            last = m.group(1).lower()
            info[last] = m.group(2).strip()
        elif line and last:
            info[last] = (info[last] + " " + line).strip()
    if not info:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines:
            info["title"] = lines[0]
            if len(lines) > 1:
                info["description"] = " ".join(lines[1:])
    return info


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "item"


def nice_title(stem):
    words = re.sub(r"[-_]+", " ", stem).strip()
    return words[:1].upper() + words[1:] if words else stem


def image_size(path):
    """Width and height from the file header (PNG, GIF, WebP), or None."""
    try:
        with path.open("rb") as f:
            head = f.read(64)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            chunk = head[12:16]
            if chunk == b"VP8X":
                w = int.from_bytes(head[24:27], "little") + 1
                h = int.from_bytes(head[27:30], "little") + 1
                return w, h
            if chunk == b"VP8L":
                b = int.from_bytes(head[21:25], "little")
                return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
            if chunk == b"VP8 ":
                w, h = struct.unpack("<HH", head[26:30])
                return w & 0x3FFF, h & 0x3FFF
    except OSError:
        pass
    return None


def added_date(path):
    """Date the file was first committed, falling back to its modified time."""
    try:
        out = subprocess.run(
            ["git", "log", "--diff-filter=A", "--follow", "--format=%cI", "--", str(path.relative_to(ROOT))],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
        ).stdout.split()
        if out:
            return out[-1][:10]
    except (OSError, subprocess.SubprocessError):
        pass
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d")


def scan_album(folder, album_id):
    rel = folder.relative_to(ROOT).as_posix()
    info = read_info(folder / "album.txt")
    if not (folder / "album.txt").is_file():
        warn(f'"{rel}" has no album.txt, so the album is titled "{nice_title(folder.name)}".')

    pieces, used = [], set()
    for f in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        frel = f.relative_to(ROOT).as_posix()
        if f.name.startswith("."):
            continue
        if f.is_dir():
            warn(f'"{frel}" is a folder inside an album. Albums are one level deep, so it was skipped.')
            continue
        ext = f.suffix.lower()
        if ext == ".txt" or f.stem.lower().endswith("-thumb"):
            continue
        if ext in BLURRY_EXT:
            warn(f'"{frel}" is a JPEG, which blurs pixel edges. It was included, but PNG keeps pixels sharp.')
        elif ext not in IMAGE_EXT:
            warn(f'"{frel}" isn\'t an image the site shows (.png, .gif, .webp), so it was skipped.')
            continue
        mb = f.stat().st_size / 1_048_576
        if mb > MAX_MB:
            error(f'"{frel}" is {mb:.1f} MB. Keep images under {MAX_MB} MB (was it exported at 1x scale?).')
            continue
        if mb > WARN_MB:
            warn(f'"{frel}" is {mb:.1f} MB. Was it exported at 1x scale?')
        if f.name != f.name.strip() or "#" in f.name or "?" in f.name:
            warn(f'"{frel}" has spaces at the ends or a # or ? in its name, which can break links. Consider renaming it.')

        meta = read_info(f.with_suffix(".txt"))
        pid, n = slug(f.stem), 2
        while pid in used:
            pid, n = f"{slug(f.stem)}-{n}", n + 1
        used.add(pid)
        size = image_size(f)
        piece = {
            "id": pid,
            "title": meta.get("title") or nice_title(f.stem),
            "file": frel,
            "date": meta.get("date") or added_date(f),
        }
        if size:
            piece["width"], piece["height"] = size
        for k in ("description", "artist"):
            if meta.get(k):
                piece[k] = meta[k]
        thumb = next((t for t in folder.glob(f"{f.stem}-thumb.*") if t.suffix.lower() in IMAGE_EXT | BLURRY_EXT), None)
        if thumb:
            piece["thumb"] = thumb.relative_to(ROOT).as_posix()
        pieces.append(piece)

    for t in folder.glob("*.txt"):
        if t.name != "album.txt" and not any(p["file"].rsplit(".", 1)[0] == t.with_suffix("").relative_to(ROOT).as_posix() for p in pieces):
            warn(f'"{t.relative_to(ROOT).as_posix()}" doesn\'t match any image name in its folder, so it was ignored.')

    if not pieces:
        warn(f'"{rel}" has no images yet, so the album is hidden.')
        return None

    pieces.sort(key=lambda p: (p["date"], p["title"].lower()), reverse=True)

    cover = pieces[0]
    if info.get("cover"):
        want = info["cover"].strip().lower()
        match = next((p for p in pieces if p["file"].rsplit("/", 1)[-1].lower() == want or p["id"] == slug(Path(want).stem)), None)
        if match:
            cover = match
        else:
            warn(f'Cover "{info["cover"]}" in {rel}/album.txt doesn\'t match an image in that folder. Using the newest image.')

    album = {
        "id": album_id,
        "title": info.get("title") or nice_title(folder.name),
        "cover": cover.get("thumb") or cover["file"],
        "updated": pieces[0]["date"],
        "art": pieces,
    }
    if info.get("description"):
        album["description"] = info["description"]
    if info.get("order"):
        try:
            album["order"] = float(info["order"])
        except ValueError:
            warn(f'Order "{info["order"]}" in {rel}/album.txt should be a number, like 1 or 2. Ignored.')
    return album


def build():
    site = read_info(ROOT / "site.txt")
    if not ART.is_dir():
        error('There\'s no "art" folder. Create it and add a folder for each album.')
        return None

    albums, used = [], set()
    loose = [f for f in ART.iterdir() if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in IMAGE_EXT | BLURRY_EXT]
    for f in loose:
        warn(f'"{f.relative_to(ROOT).as_posix()}" is directly in art/, not in an album folder, so it won\'t appear. Move it into a folder.')

    for folder in sorted((d for d in ART.iterdir() if d.is_dir() and not d.name.startswith(".")), key=lambda p: p.name.lower()):
        aid, n = slug(folder.name), 2
        while aid in used:
            aid, n = f"{slug(folder.name)}-{n}", n + 1
        used.add(aid)
        album = scan_album(folder, aid)
        if album:
            albums.append(album)

    # Albums with an Order come first (lowest number first); the rest by most recent update.
    albums.sort(key=lambda a: a["updated"], reverse=True)
    albums.sort(key=lambda a: a.get("order", float("inf")))

    if not albums:
        warn("No albums with images yet. Add a folder inside art/ and put PNGs in it.")
    return {
        "title": site.get("title") or "Pixel art",
        "description": site.get("description", ""),
        "albums": albums,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="folder to build the site into (omit to only check)")
    args = ap.parse_args()

    data = build()
    for w in warnings:
        print(f"::warning::{w}" if IN_ACTIONS else f"WARNING: {w}")
    for e in errors:
        print(f"::error::{e}" if IN_ACTIONS else f"ERROR: {e}")
    if errors or data is None:
        sys.exit(1)

    count = sum(len(a["art"]) for a in data["albums"])
    if args.out:
        out = (ROOT / args.out).resolve()
        if out == ROOT or ROOT not in out.parents:
            sys.exit("ERROR: --out must be a folder inside the repository, like _site.")
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        shutil.copy2(ROOT / "index.html", out / "index.html")
        (out / ".nojekyll").touch()
        for album in data["albums"]:
            for p in album["art"]:
                for key in ("file", "thumb"):
                    if p.get(key):
                        dest = out / p[key]
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(ROOT / p[key], dest)
        (out / "gallery.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Built {len(data['albums'])} album(s), {count} piece(s) into {out.relative_to(ROOT)}/")
    else:
        print(f"OK: {len(data['albums'])} album(s), {count} piece(s).")


if __name__ == "__main__":
    main()
