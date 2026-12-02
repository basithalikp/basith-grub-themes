#!/usr/bin/env python3
"""Procedural asset synthesizer for GRUB Multiverse Themes.

Generates 1920x1080 RGBA backgrounds, 9-slice pixmaps (selection bars,
item frames, menu boxes, progress bars), 32x32 distro/kernel icons, and
.pf2 bitmap fonts via grub-mkfont for all six themes.
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

ROOT_DIR = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT_DIR / "themes"

WIDTH = 1920
HEIGHT = 1080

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


def hex_rgba(hex_str: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    """Convert #RRGGBB hex string to RGBA tuple."""
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def find_system_font(candidates: List[str]) -> Optional[Path]:
    """Search /usr/share/fonts for the first matching font filename."""
    font_root = Path("/usr/share/fonts")
    if not font_root.exists():
        return None
    indexed: Dict[str, Path] = {}
    for p in font_root.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".ttf", ".otf"}:
            indexed.setdefault(p.name, p)
    for name in candidates:
        if name in indexed:
            return indexed[name]
    # Fallback: any .ttf in /usr/share/fonts
    for p in indexed.values():
        return p
    return None


def save_nine_slice(
    img: Image.Image,
    out_dir: Path,
    prefix: str,
    left: int,
    top: int,
    right: int,
    bottom: int,
) -> None:
    """Slice an RGBA image into 9 GRUB2 pixmap tiles and save them."""
    w, h = img.size
    cx1, cx2 = left, w - right
    cy1, cy2 = top, h - bottom

    regions = {
        "nw": (0, 0, cx1, cy1),
        "n": (cx1, 0, cx2, cy1),
        "ne": (cx2, 0, w, cy1),
        "w": (0, cy1, cx1, cy2),
        "c": (cx1, cy1, cx2, cy2),
        "e": (cx2, cy1, w, cy2),
        "sw": (0, cy2, cx1, h),
        "s": (cx1, cy2, cx2, h),
        "se": (cx2, cy2, w, h),
    }
    for suffix, box in regions.items():
        tile = img.crop(box)
        tile.save(out_dir / f"{prefix}_{suffix}.png", "PNG")


def make_box_image(
    w: int,
    h: int,
    fill: Tuple[int, int, int, int],
    outline: Optional[Tuple[int, int, int, int]] = None,
    outline_width: int = 1,
    radius: int = 0,
    left_accent: Optional[Tuple[int, int, int, int]] = None,
    left_accent_width: int = 0,
) -> Image.Image:
    """Render a rounded or crisp rectangular box for 9-slice generation."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    if radius > 0:
        draw.rounded_rectangle(
            [0, 0, w - 1, h - 1],
            radius=radius,
            fill=fill,
            outline=outline,
            width=outline_width,
        )
    else:
        draw.rectangle(
            [0, 0, w - 1, h - 1],
            fill=fill,
            outline=outline,
            width=outline_width,
        )
    if left_accent and left_accent_width > 0:
        draw.rectangle([0, 0, left_accent_width - 1, h - 1], fill=left_accent)
    return img


# ---------------------------------------------------------------------------
# Background Renderers (1920x1080)
# ---------------------------------------------------------------------------


def bg_sovereign_chassis() -> Image.Image:
    """01: Obsidian (#050505) plane bisected by 2px crimson & emerald neural vectors."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba("#050505"))
    draw = ImageDraw.Draw(img)

    # Subtle dark structural grid
    grid_col = hex_rgba("#121215")
    for x in range(0, WIDTH, 96):
        draw.line([(x, 0), (x, HEIGHT)], fill=grid_col, width=1)
    for y in range(0, HEIGHT, 96):
        draw.line([(0, y), (WIDTH, y)], fill=grid_col, width=1)

    crimson = hex_rgba("#DC2626")
    emerald = hex_rgba("#10B981")

    # Bisecting geometric neural vectors (right-side architectural spine)
    draw.line([(1220, 0), (1420, 380), (1420, 700), (1260, HEIGHT)], fill=crimson, width=2)
    draw.line([(1232, 0), (1432, 380), (1432, 700), (1272, HEIGHT)], fill=emerald, width=2)

    # Secondary horizontal neural taps
    draw.line([(1420, 380), (WIDTH, 380)], fill=crimson, width=2)
    draw.line([(1432, 700), (WIDTH, 700)], fill=emerald, width=2)

    # Crisp corner brackets around menu zone
    bracket = hex_rgba("#27272A")
    draw.line([(160, 220), (160, 180), (200, 180)], fill=crimson, width=2)
    draw.line([(1140, 860), (1140, 900), (1100, 900)], fill=emerald, width=2)
    draw.rectangle([160, 180, 1140, 900], outline=bracket, width=1)
    return img


def bg_monadic_materiality() -> Image.Image:
    """02: Pure OLED #000000 canvas with tonal #141416 card (28px corner radii)."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba("#000000"))
    draw = ImageDraw.Draw(img)

    # Centered tonal container card
    card_x1, card_y1 = 340, 190
    card_x2, card_y2 = 1580, 890
    draw.rounded_rectangle(
        [card_x1, card_y1, card_x2, card_y2],
        radius=28,
        fill=hex_rgba("#141416"),
        outline=hex_rgba("#27272A"),
        width=1,
    )
    # Subtle top pill accent indicator
    draw.rounded_rectangle(
        [910, 214, 1010, 218],
        radius=2,
        fill=hex_rgba("#3F3F46"),
    )
    return img


def bg_hypervisors_crucible() -> Image.Image:
    """03: Slate-black (#090D16) matrix with 12% orthogonal mesh, WireGuard topology & ticks."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba("#090D16"))
    draw = ImageDraw.Draw(img)

    # 12% opacity orthogonal mesh lines
    mesh = hex_rgba("#94A3B8", alpha=31)
    for x in range(0, WIDTH, 64):
        draw.line([(x, 0), (x, HEIGHT)], fill=mesh, width=1)
    for y in range(0, HEIGHT, 64):
        draw.line([(0, y), (WIDTH, y)], fill=mesh, width=1)

    # Coordinate ticks along top and left margins
    tick = hex_rgba("#38BDF8", alpha=90)
    for x in range(64, WIDTH, 64):
        h_len = 12 if x % 256 == 0 else 6
        draw.line([(x, 0), (x, h_len)], fill=tick, width=1)
    for y in range(64, HEIGHT, 64):
        w_len = 12 if y % 256 == 0 else 6
        draw.line([(0, y), (w_len, y)], fill=tick, width=1)

    # WireGuard node topology graph on right quadrant
    nodes = [
        (1360, 260),
        (1580, 200),
        (1720, 380),
        (1500, 480),
        (1340, 620),
        (1640, 680),
        (1760, 840),
    ]
    edge_col = hex_rgba("#38BDF8", alpha=55)
    edges = [(0, 1), (1, 2), (0, 3), (2, 3), (3, 4), (3, 5), (5, 6), (2, 5)]
    for a, b in edges:
        draw.line([nodes[a], nodes[b]], fill=edge_col, width=1)
    for nx, ny in nodes:
        draw.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=hex_rgba("#090D16"), outline=hex_rgba("#38BDF8", 160), width=2)

    return img


def bg_monarch_containment() -> Image.Image:
    """04: Bathymetric contour grid (#040B14) + stylized dorsal silhouette in Cherenkov cyan (#00F0FF)."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba("#040B14"))
    draw = ImageDraw.Draw(img)

    contour_col = hex_rgba("#0EA5E9", alpha=38)
    # Bathymetric concentric contour arcs
    cx, cy = 1480, 620
    for r in range(120, 1400, 70):
        pts = []
        for deg in range(0, 365, 10):
            rad = math.radians(deg)
            wobble = 1.0 + 0.08 * math.sin(3 * rad + r * 0.01) + 0.05 * math.cos(5 * rad)
            px = cx + r * wobble * math.cos(rad)
            py = cy + r * 0.72 * wobble * math.sin(rad)
            pts.append((px, py))
        draw.line(pts, fill=contour_col, width=1)

    # Stylized dorsal silhouette glowing with Cherenkov cyan (#00F0FF)
    cyan_glow = hex_rgba("#00F0FF", alpha=60)
    cyan_core = hex_rgba("#00F0FF", alpha=230)
    spine_pts = [
        (1360, 920),
        (1395, 760),
        (1355, 720),
        (1420, 620),
        (1375, 570),
        (1450, 470),
        (1410, 420),
        (1490, 310),
        (1525, 360),
        (1570, 490),
        (1595, 650),
        (1630, 920),
    ]
    draw.polygon(spine_pts, fill=hex_rgba("#061829"), outline=cyan_core)
    draw.line(spine_pts[:9], fill=cyan_glow, width=6)
    draw.line(spine_pts[:9], fill=cyan_core, width=2)

    return img


def bg_nocturnal_familiar() -> Image.Image:
    """05: Matte charcoal (#121212) + geometric feline silhouette at menu top-right + #F59E0B eyes."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba("#121212"))
    draw = ImageDraw.Draw(img)

    # Menu bounding box is at left=20%, top=28%, width=60%, height=50%
    # Top-right of menu box: x = 1920 * 0.80 = 1536, y = 1080 * 0.28 = 302
    menu_x1 = int(WIDTH * 0.20)
    menu_y1 = int(HEIGHT * 0.28)
    menu_x2 = int(WIDTH * 0.80)
    menu_y2 = int(HEIGHT * 0.78)

    # Subtle framing line for the menu bounding box
    draw.rectangle([menu_x1, menu_y1, menu_x2, menu_y2], outline=hex_rgba("#262626"), width=1)

    # Geometric feline silhouette perched at (menu_x2 - 80, menu_y1)
    cat_base_x = menu_x2 - 54
    cat_base_y = menu_y1
    cat_col = hex_rgba("#080808")
    cat_edge = hex_rgba("#2E2E32")

    # Body + tail + head + pointed ears
    body = [
        (cat_base_x - 36, cat_base_y),
        (cat_base_x - 30, cat_base_y - 34),
        (cat_base_x - 24, cat_base_y - 54),  # left ear base
        (cat_base_x - 22, cat_base_y - 70),  # left ear tip
        (cat_base_x - 10, cat_base_y - 58),  # crown
        (cat_base_x + 2, cat_base_y - 70),   # right ear tip
        (cat_base_x + 6, cat_base_y - 54),   # right ear base
        (cat_base_x + 12, cat_base_y - 32),
        (cat_base_x + 18, cat_base_y),
    ]
    draw.polygon(body, fill=cat_col, outline=cat_edge)
    # Minimalist geometric tail curving down along the right edge
    draw.line(
        [
            (cat_base_x + 16, cat_base_y - 4),
            (cat_base_x + 32, cat_base_y + 12),
            (cat_base_x + 32, cat_base_y + 44),
        ],
        fill=cat_edge,
        width=4,
    )

    # Two #F59E0B amber eye pixels
    amber = hex_rgba("#F59E0B")
    draw.rectangle([cat_base_x - 18, cat_base_y - 48, cat_base_x - 15, cat_base_y - 45], fill=amber)
    draw.rectangle([cat_base_x - 5, cat_base_y - 48, cat_base_x - 2, cat_base_y - 45], fill=amber)

    return img


def bg_brutalist_tungsten() -> Image.Image:
    """06: Brushed gunmetal (#1C1E21) + chamfered industrial framing (#4B5563) + metric hash marks."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), hex_rgba("#1C1E21"))
    draw = ImageDraw.Draw(img)

    # Subtle horizontal brushed metal striations
    for y in range(0, HEIGHT, 4):
        shade = 28 + (y % 12 == 0) * 3
        draw.line([(0, y), (WIDTH, y)], fill=(shade, shade + 2, shade + 5, 255), width=1)

    steel = hex_rgba("#4B5563")
    amber = hex_rgba("#F97316")

    # Chamfered industrial outer frame
    m = 48
    c = 36
    frame_pts = [
        (m + c, m),
        (WIDTH - m - c, m),
        (WIDTH - m, m + c),
        (WIDTH - m, HEIGHT - m - c),
        (WIDTH - m - c, HEIGHT - m),
        (m + c, HEIGHT - m),
        (m, HEIGHT - m - c),
        (m, m + c),
        (m + c, m),
    ]
    draw.line(frame_pts, fill=steel, width=2)

    # Calibrated metric hash marks along top & bottom rails
    for x in range(160, WIDTH - 160, 20):
        tick_h = 16 if (x - 160) % 100 == 0 else 8
        col = amber if (x - 160) % 200 == 0 else steel
        draw.line([(x, m), (x, m + tick_h)], fill=col, width=2 if col == amber else 1)
        draw.line([(x, HEIGHT - m - tick_h), (x, HEIGHT - m)], fill=col, width=2 if col == amber else 1)

    return img


# ---------------------------------------------------------------------------
# Icon Generator (32x32)
# ---------------------------------------------------------------------------


def generate_icons(icons_dir: Path, fg: Tuple[int, int, int, int], accent: Tuple[int, int, int, int]) -> None:
    """Generate minimal monochrome/duotone 32x32 distro & kernel icons."""
    def new_icon() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
        im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)

    # arch.png: sharp geometric A chevron
    im, d = new_icon()
    d.polygon([(16, 4), (27, 27), (21, 27), (16, 16), (11, 27), (5, 27)], fill=accent)
    d.polygon([(16, 18), (19, 27), (13, 27)], fill=(0, 0, 0, 0))
    im.save(icons_dir / "arch.png", "PNG")

    # cachyos.png: stylized C-chevron
    im, d = new_icon()
    d.arc([5, 5, 27, 27], start=45, end=315, fill=accent, width=4)
    d.rectangle([18, 13, 26, 19], fill=fg)
    im.save(icons_dir / "cachyos.png", "PNG")

    # linux.png: minimal kernel node/diamond
    im, d = new_icon()
    d.polygon([(16, 4), (28, 16), (16, 28), (4, 16)], outline=fg, width=2)
    d.ellipse([12, 12, 20, 20], fill=accent)
    im.save(icons_dir / "linux.png", "PNG")

    # efi.png: firmware chip / square with pins
    im, d = new_icon()
    d.rectangle([9, 9, 23, 23], outline=fg, width=2)
    d.rectangle([13, 13, 19, 19], fill=accent)
    for pos in (12, 16, 20):
        d.line([(pos, 5), (pos, 9)], fill=fg, width=2)
        d.line([(pos, 23), (pos, 27)], fill=fg, width=2)
    im.save(icons_dir / "efi.png", "PNG")

    # recovery.png: shield / cross
    im, d = new_icon()
    d.polygon([(6, 6), (26, 6), (26, 18), (16, 28), (6, 18)], outline=accent, width=2)
    d.line([(16, 10), (16, 20)], fill=fg, width=2)
    d.line([(11, 15), (21, 15)], fill=fg, width=2)
    im.save(icons_dir / "recovery.png", "PNG")


# ---------------------------------------------------------------------------
# Theme Registry & Synthesis
# ---------------------------------------------------------------------------

THEME_SPECS: List[Dict] = [
    {
        "name": "01-sovereign-chassis",
        "bg": bg_sovereign_chassis,
        "fg": "#E4E4E7",
        "accent": "#DC2626",
        "accent2": "#10B981",
        "select_fill": ("#18181B", 230),
        "select_outline": ("#DC2626", 255),
        "select_radius": 0,
        "select_left_accent": ("#10B981", 255),
        "item_fill": ("#09090B", 160),
        "item_outline": ("#27272A", 180),
        "font_kind": "mono",
    },
    {
        "name": "02-monadic-materiality",
        "bg": bg_monadic_materiality,
        "fg": "#F4F4F5",
        "accent": "#A1A1AA",
        "accent2": "#FFFFFF",
        "select_fill": ("#27272A", 245),
        "select_outline": ("#3F3F46", 255),
        "select_radius": 18,
        "select_left_accent": None,
        "item_fill": ("#141416", 0),
        "item_outline": None,
        "font_kind": "sans",
    },
    {
        "name": "03-hypervisors-crucible",
        "bg": bg_hypervisors_crucible,
        "fg": "#CBD5E1",
        "accent": "#38BDF8",
        "accent2": "#0EA5E9",
        "select_fill": ("#0F172A", 220),
        "select_outline": ("#38BDF8", 220),
        "select_radius": 0,
        "select_left_accent": ("#38BDF8", 255),
        "item_fill": ("#090D16", 120),
        "item_outline": ("#1E293B", 160),
        "font_kind": "mono",
    },
    {
        "name": "04-monarch-containment",
        "bg": bg_monarch_containment,
        "fg": "#E0F2FE",
        "accent": "#00F0FF",
        "accent2": "#0284C7",
        "select_fill": ("#082F49", 220),
        "select_outline": ("#00F0FF", 240),
        "select_radius": 4,
        "select_left_accent": ("#00F0FF", 255),
        "item_fill": ("#040B14", 150),
        "item_outline": ("#0C4A6E", 160),
        "font_kind": "mono",
    },
    {
        "name": "05-nocturnal-familiar",
        "bg": bg_nocturnal_familiar,
        "fg": "#D4D4D8",
        "accent": "#F59E0B",
        "accent2": "#FBBF24",
        "select_fill": ("#1F1F23", 240),
        "select_outline": ("#F59E0B", 220),
        "select_radius": 6,
        "select_left_accent": ("#F59E0B", 255),
        "item_fill": ("#121212", 0),
        "item_outline": None,
        "font_kind": "mono",
    },
    {
        "name": "06-brutalist-tungsten",
        "bg": bg_brutalist_tungsten,
        "fg": "#E5E7EB",
        "accent": "#F97316",
        "accent2": "#9CA3AF",
        "select_fill": ("#2A2D32", 245),
        "select_outline": ("#F97316", 255),
        "select_radius": 0,
        "select_left_accent": ("#F97316", 255),
        "item_fill": ("#1C1E21", 190),
        "item_outline": ("#4B5563", 200),
        "font_kind": "mono",
    },
]


def compile_fonts(fonts_dir: Path, mono_font: Path, sans_font: Path) -> None:
    """Compile 16px and 24px .pf2 fonts via grub-mkfont."""
    jobs = [
        ("MultiverseMono", 16, mono_font, fonts_dir / "mono_16.pf2"),
        ("MultiverseMono", 24, mono_font, fonts_dir / "mono_24.pf2"),
        ("MultiverseSans", 16, sans_font, fonts_dir / "sans_16.pf2"),
        ("MultiverseSans", 24, sans_font, fonts_dir / "sans_24.pf2"),
    ]
    for family, size, src, dst in jobs:
        subprocess.run(
            ["grub-mkfont", "-n", family, "-s", str(size), "-o", str(dst), str(src)],
            check=True,
            stdout=subprocess.DEVNULL,
        )


def synthesize_all() -> None:
    mono_font = find_system_font(MONO_FONT_CANDIDATES)
    sans_font = find_system_font(SANS_FONT_CANDIDATES) or mono_font
    if mono_font is None or sans_font is None:
        raise RuntimeError("No TTF/OTF fonts found under /usr/share/fonts")

    print(f"[fonts] mono={mono_font.name}, sans={sans_font.name}")

    for spec in THEME_SPECS:
        name = spec["name"]
        theme_dir = THEMES_DIR / name
        assets_dir = theme_dir / "assets"
        icons_dir = assets_dir / "icons"
        fonts_dir = theme_dir / "fonts"
        icons_dir.mkdir(parents=True, exist_ok=True)
        fonts_dir.mkdir(parents=True, exist_ok=True)

        # 1. Background (1920x1080)
        bg_img: Image.Image = spec["bg"]()
        bg_img.save(assets_dir / "background.png", "PNG")

        # 2. 9-slice selection bar
        sel_fill = hex_rgba(*spec["select_fill"])
        sel_out = hex_rgba(*spec["select_outline"]) if spec["select_outline"] else None
        sel_left = hex_rgba(*spec["select_left_accent"]) if spec["select_left_accent"] else None
        sel_box = make_box_image(
            64,
            40,
            fill=sel_fill,
            outline=sel_out,
            outline_width=1,
            radius=spec["select_radius"],
            left_accent=sel_left,
            left_accent_width=4 if sel_left else 0,
        )
        save_nine_slice(sel_box, assets_dir, "select", 10, 10, 10, 10)

        # 3. 9-slice unselected item bar
        item_fill = hex_rgba(*spec["item_fill"])
        item_out = hex_rgba(*spec["item_outline"]) if spec["item_outline"] else None
        item_box = make_box_image(
            64,
            40,
            fill=item_fill,
            outline=item_out,
            outline_width=1,
            radius=spec["select_radius"],
        )
        save_nine_slice(item_box, assets_dir, "item", 10, 10, 10, 10)

        # 4. 9-slice progress bar track & highlight
        track_box = make_box_image(
            48,
            16,
            fill=hex_rgba("#18181B", 200),
            outline=hex_rgba(spec["accent"], 90),
            outline_width=1,
            radius=4 if spec["select_radius"] > 0 else 0,
        )
        save_nine_slice(track_box, assets_dir, "progress_bar", 6, 4, 6, 4)

        hl_box = make_box_image(
            48,
            16,
            fill=hex_rgba(spec["accent"], 235),
            outline=None,
            radius=4 if spec["select_radius"] > 0 else 0,
        )
        save_nine_slice(hl_box, assets_dir, "progress_highlight", 6, 4, 6, 4)

        # 5. Distro & kernel icons
        generate_icons(icons_dir, hex_rgba(spec["fg"]), hex_rgba(spec["accent"]))

        # 6. Bitmap fonts (.pf2)
        compile_fonts(fonts_dir, mono_font, sans_font)

        print(f"[ok] synthesized assets for {name}")


if __name__ == "__main__":
    synthesize_all()
