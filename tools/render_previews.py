#!/usr/bin/env python3
"""Accurate GRUB2 theme preview renderer.

Parses each theme's theme.txt, composites its real background.png, 9-slice
item/selection/progress pixmaps, 32x32 distro icons, and system fonts into
<theme_dir>/preview.png at 1920x1080.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT_DIR / "themes"

WIDTH = 1920
HEIGHT = 1080

SAMPLE_ENTRIES = [
    ("Arch Linux", "arch.png"),
    ("CachyOS (linux-cachyos)", "cachyos.png"),
    ("Arch Linux (linux-zen)", "linux.png"),
    ("Arch Linux (fallback initramfs)", "recovery.png"),
    ("UEFI Firmware Settings", "efi.png"),
]

MONO_FONT_CANDIDATES = [
    "JetBrainsMono-Regular.ttf",
    "JetBrainsMonoNerdFontMono-Regular.ttf",
    "CaskaydiaCoveNerdFontMono-Regular.ttf",
    "DejaVuSansMono.ttf",
    "AdwaitaMono-Regular.ttf",
    "NotoSansMono-Regular.ttf",
    "LiberationMono-Regular.ttf",
]

SANS_FONT_CANDIDATES = [
    "Inter-Regular.ttf",
    "Inter-Regular.otf",
    "InterVariable.ttf",
    "DejaVuSans.ttf",
    "NotoSans-Regular.ttf",
    "LiberationSans-Regular.ttf",
]


def find_font(candidates: List[str]) -> Optional[Path]:
    font_root = Path("/usr/share/fonts")
    indexed: Dict[str, Path] = {}
    for p in font_root.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".ttf", ".otf"}:
            indexed.setdefault(p.name, p)
    for name in candidates:
        if name in indexed:
            return indexed[name]
    for p in indexed.values():
        return p
    return None


def hex_rgba(hex_str: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    h = hex_str.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def parse_dim(val: str, total: int) -> int:
    val = val.strip()
    if val.endswith("%"):
        return int(round(float(val[:-1]) / 100.0 * total))
    return int(float(val))


def parse_theme_txt(path: Path) -> Dict:
    """Parse global properties, + boot_menu, and + progress_bar from theme.txt."""
    data: Dict = {"global": {}, "boot_menu": {}, "progress_bar": {}}
    section = "global"
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("+ boot_menu"):
            section = "boot_menu"
            continue
        if line.startswith("+ progress_bar"):
            section = "progress_bar"
            continue
        if line == "}":
            section = "global"
            continue
        m = re.match(r'^([A-Za-z0-9_-]+)\s*[:=]\s*"?([^"]*)"?$', line)
        if m:
            data[section][m.group(1)] = m.group(2)
    return data


def render_nine_slice(theme_dir: Path, pattern: str, target_w: int, target_h: int) -> Image.Image:
    """Assemble and scale a 9-slice GRUB2 pixmap to (target_w, target_h)."""
    tiles = {
        s: Image.open(theme_dir / pattern.replace("*", s)).convert("RGBA")
        for s in ("nw", "n", "ne", "w", "c", "e", "sw", "s", "se")
    }
    lw, th = tiles["nw"].size
    rw, bh = tiles["se"].size

    # Clamp corner dimensions if target is smaller
    lw = min(lw, target_w // 2)
    rw = min(rw, target_w - lw)
    th = min(th, target_h // 2)
    bh = min(bh, target_h - th)

    cw = max(1, target_w - lw - rw)
    ch = max(1, target_h - th - bh)

    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    out.paste(tiles["nw"].resize((lw, th), Image.Resampling.BILINEAR), (0, 0))
    out.paste(tiles["n"].resize((cw, th), Image.Resampling.BILINEAR), (lw, 0))
    out.paste(tiles["ne"].resize((rw, th), Image.Resampling.BILINEAR), (lw + cw, 0))

    out.paste(tiles["w"].resize((lw, ch), Image.Resampling.BILINEAR), (0, th))
    out.paste(tiles["c"].resize((cw, ch), Image.Resampling.BILINEAR), (lw, th))
    out.paste(tiles["e"].resize((rw, ch), Image.Resampling.BILINEAR), (lw + cw, th))

    out.paste(tiles["sw"].resize((lw, bh), Image.Resampling.BILINEAR), (0, th + ch))
    out.paste(tiles["s"].resize((cw, bh), Image.Resampling.BILINEAR), (lw, th + ch))
    out.paste(tiles["se"].resize((rw, bh), Image.Resampling.BILINEAR), (lw + cw, th + ch))
    return out


def load_pil_font(font_spec: str, mono_path: Path, sans_path: Path) -> ImageFont.FreeTypeFont:
    parts = font_spec.split()
    size = int(parts[-1]) if parts and parts[-1].isdigit() else 16
    path = sans_path if "Sans" in font_spec else mono_path
    return ImageFont.truetype(str(path), size=size)


def render_theme_preview(theme_dir: Path, mono_path: Path, sans_path: Path) -> Path:
    spec = parse_theme_txt(theme_dir / "theme.txt")
    g = spec["global"]
    bm = spec["boot_menu"]
    pb = spec["progress_bar"]

    # 1. Background
    bg_color = hex_rgba(g.get("desktop-color", "#000000"))
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), bg_color)
    if "desktop-image" in g:
        bg_img = Image.open(theme_dir / g["desktop-image"]).convert("RGBA")
        if bg_img.size != (WIDTH, HEIGHT):
            bg_img = bg_img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        canvas.alpha_composite(bg_img)

    # 2. Boot Menu
    menu_x = parse_dim(bm.get("left", "10%"), WIDTH)
    menu_y = parse_dim(bm.get("top", "20%"), HEIGHT)
    menu_w = parse_dim(bm.get("width", "50%"), WIDTH)
    item_h = int(bm.get("item_height", "36"))
    item_pad = int(bm.get("item_padding", "10"))
    item_space = int(bm.get("item_spacing", "6"))
    icon_w = int(bm.get("icon_width", "24"))
    icon_h = int(bm.get("icon_height", "24"))
    icon_space = int(bm.get("item_icon_space", "12"))

    item_font = load_pil_font(bm.get("item_font", "MultiverseMono Regular 16"), mono_path, sans_path)
    sel_font = load_pil_font(bm.get("selected_item_font", "MultiverseMono Regular 16"), mono_path, sans_path)
    item_col = hex_rgba(bm.get("item_color", "#CCCCCC"))
    sel_col = hex_rgba(bm.get("selected_item_color", "#FFFFFF"))

    item_pix = bm.get("item_pixmap_style")
    sel_pix = bm.get("selected_item_pixmap_style")

    draw = ImageDraw.Draw(canvas)
    row_h = item_h + item_pad
    cur_y = menu_y

    for idx, (label, icon_name) in enumerate(SAMPLE_ENTRIES):
        is_selected = idx == 0
        pix_pattern = sel_pix if is_selected else item_pix
        if pix_pattern:
            bar = render_nine_slice(theme_dir, pix_pattern, menu_w, row_h)
            canvas.alpha_composite(bar, (menu_x, cur_y))

        # Icon
        icon_path = theme_dir / "assets" / "icons" / icon_name
        ix = menu_x + 16
        iy = cur_y + (row_h - icon_h) // 2
        if icon_path.is_file():
            icon = Image.open(icon_path).convert("RGBA").resize((icon_w, icon_h), Image.Resampling.LANCZOS)
            canvas.alpha_composite(icon, (ix, iy))

        # Label text
        font = sel_font if is_selected else item_font
        col = sel_col if is_selected else item_col
        tx = ix + icon_w + icon_space
        bbox = draw.textbbox((0, 0), label, font=font)
        text_h = bbox[3] - bbox[1]
        ty = cur_y + (row_h - text_h) // 2 - bbox[1]
        draw.text((tx, ty), label, font=font, fill=col)

        cur_y += row_h + item_space

    # 3. Progress Bar (showing 65% timeout progress)
    if pb:
        pb_x = parse_dim(pb.get("left", "10%"), WIDTH)
        pb_y = parse_dim(pb.get("top", "84%"), HEIGHT)
        pb_w = parse_dim(pb.get("width", "50%"), WIDTH)
        pb_h = parse_dim(pb.get("height", "14"), HEIGHT)

        if "bar_style" in pb:
            track = render_nine_slice(theme_dir, pb["bar_style"], pb_w, pb_h)
            canvas.alpha_composite(track, (pb_x, pb_y))
        if "highlight_style" in pb:
            hl_w = max(24, int(pb_w * 0.65))
            hl = render_nine_slice(theme_dir, pb["highlight_style"], hl_w, pb_h)
            canvas.alpha_composite(hl, (pb_x, pb_y))

        pb_font = load_pil_font(pb.get("font", "MultiverseMono Regular 16"), mono_path, sans_path)
        pb_col = hex_rgba(pb.get("text_color", "#FFFFFF"))
        pb_text = "3s remaining"
        tb = draw.textbbox((0, 0), pb_text, font=pb_font)
        tw = tb[2] - tb[0]
        draw.text((pb_x + pb_w - tw, pb_y - (tb[3] - tb[1]) - 8), pb_text, font=pb_font, fill=pb_col)

    out_path = theme_dir / "preview.png"
    canvas.convert("RGB").save(out_path, "PNG")
    return out_path


def main() -> None:
    mono_path = find_font(MONO_FONT_CANDIDATES)
    sans_path = find_font(SANS_FONT_CANDIDATES) or mono_path
    if mono_path is None or sans_path is None:
        raise RuntimeError("No fonts found under /usr/share/fonts")

    for theme_dir in sorted(THEMES_DIR.iterdir()):
        if theme_dir.is_dir() and (theme_dir / "theme.txt").is_file():
            out = render_theme_preview(theme_dir, mono_path, sans_path)
            print(f"[ok] {out}")


if __name__ == "__main__":
    main()
