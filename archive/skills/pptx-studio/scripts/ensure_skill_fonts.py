#!/usr/bin/env python3
"""Download required PPTX Studio faces into the skill font library.

Template typefaces must not degrade. Missing families are fetched from the
GitHub URLs in assets/fonts/catalog.json, then copied into the local
fontconfig dir and the Windows user font folder when those paths exist.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = SKILL_ROOT / "assets" / "fonts" / "catalog.json"
FONT_DIR = SKILL_ROOT / "assets" / "fonts"
WSL_FONT_DIR = Path.home() / ".local" / "share" / "fonts" / "pptx-studio"
WIN_FONT_DIR = Path("/mnt/c/Users/AImagician/AppData/Local/Microsoft/Windows/Fonts")
MIN_BYTES = 100_000


def _load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"GET {url}", flush=True)
    request = urllib.request.Request(url, headers={"User-Agent": "pptx-studio-font-sync"})
    with urllib.request.urlopen(request, timeout=180) as response, tmp.open("wb") as handle:
        shutil.copyfileobj(response, handle)
    size = tmp.stat().st_size
    if size < MIN_BYTES:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{dest.name} is only {size} bytes from {url}")
    tmp.replace(dest)
    print(f"  wrote {dest.name} ({size} bytes)", flush=True)


def _copy_if_needed(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size == src.stat().st_size:
        return
    shutil.copy2(src, dest)


def _install_copies(src: Path) -> None:
    _copy_if_needed(src, WSL_FONT_DIR / src.name)
    if WIN_FONT_DIR.exists():
        _copy_if_needed(src, WIN_FONT_DIR / src.name)


def _seed_local(entry: dict) -> Path:
    dest = FONT_DIR / entry["file"]
    if dest.exists() and dest.stat().st_size >= MIN_BYTES:
        return dest
    for candidate in entry.get("copy_from", []):
        path = Path(candidate)
        if path.exists() and path.stat().st_size >= MIN_BYTES:
            _copy_if_needed(path, dest)
            return dest
    raise FileNotFoundError(f"local seed missing for {entry['family']}: {entry['file']}")


def _families(path: Path) -> list[str]:
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return []
    font = TTFont(path)
    names: list[str] = []
    for record in font["name"].names:
        if record.nameID not in {1, 2, 4, 16, 17}:
            continue
        try:
            names.append(record.toUnicode())
        except Exception:
            continue
    unique = list(dict.fromkeys(names))
    extra = [f"{family} {style}" for family in unique for style in unique if family != style]
    return unique + extra


def _name_matches(expected: str, names: list[str]) -> bool:
    return any(expected == name or expected in name or name in expected for name in names)


def main() -> int:
    catalog = _load_catalog()
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    WSL_FONT_DIR.mkdir(parents=True, exist_ok=True)
    missing: list[str] = []

    for entry in catalog.get("local_seed", []):
        try:
            dest = _seed_local(entry)
        except FileNotFoundError as exc:
            missing.append(str(exc))
            continue
        _install_copies(dest)
        print(f"SEED {entry['family']} -> {dest.name}", flush=True)

    for entry in catalog["faces"]:
        dest = FONT_DIR / entry["file"]
        if not dest.exists() or dest.stat().st_size < MIN_BYTES:
            try:
                _download(entry["source"], dest)
            except Exception as exc:
                missing.append(f"{entry['family']}: {exc}")
                continue
        _install_copies(dest)
        names = _families(dest)
        expected = entry["family"]
        hit = _name_matches(expected, names)
        print(
            f"OK {expected} file={dest.name} names={names[:8]} match={hit}",
            flush=True,
        )
        if names and not hit:
            missing.append(f"{expected}: installed but name table is {names[:8]}")

    cache = shutil.which("fc-cache")
    if cache:
        subprocess.run([cache, "-f", str(WSL_FONT_DIR)], check=False, capture_output=True)

    if missing:
        print("MISSING", file=sys.stderr)
        for item in missing:
            print(f"  {item}", file=sys.stderr)
        return 1
    print("FONT_LIBRARY_READY", FONT_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
