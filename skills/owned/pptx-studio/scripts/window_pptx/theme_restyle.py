"""Compiler-owned theme restyle for imported DrawingML.

The authoring agent locks a governed theme id and optional brand hex
overrides. This module paints imported vector chrome from those tokens,
rewrites decorative picture recolor onto locked theme stops, and strips
washed accent light fills. Photograph pixels inside ``blipFill`` are never
rewritten; a lone full-bleed photograph without decorative siblings is not
tinted.
"""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any, Mapping

from .themes import (
    HEX_COLOR,
    THEME_IDS,
    BrandOverrides,
    mix_color,
    resolve_theme,
)

# Legacy compiler rewrite stack. Do not use this to overwrite a template's
# native display face (青而易橘: 方正字迹-龙吟体 简 / 演示流云楷;
# lighthouse: 演示夏行楷). Missing faces must be installed from
# assets/fonts, never degraded to YaHei or DengXian.
DISPLAY_FACE_COVER = "云峰飞云体"
DISPLAY_FACE_TITLE = "演示镇魂行楷"
DISPLAY_FACE_FALLBACK = "方正舒体"


class ThemeRestyleError(ValueError):
    """Named failure while resolving or applying a locked theme."""


_BRAND_FIELDS = ("primary", "accent", "background")
_ENERGY_CLASSES = frozenset({"brand-fill", "restrained"})
_DEFAULT_ENERGY_CLASS = "restrained"
_RESTRAINED_LIGHT_MIX = 0.38
_NEUTRAL_SATURATION = 0.12
_INK_LUMINANCE = 0.18
_PAPER_LUMINANCE = 0.85
_SURFACE_LUMINANCE = 0.93
_PRIMARY_LUMINANCE = 0.32
_ACCENT_LUMINANCE = 0.62
_BRAND_FILL_MIN_FRACTION = 0.08
_BRAND_FILL_BODY_MAX_FRACTION = 0.72
_BRAND_FILL_COVER_MAX_FRACTION = 0.95

_SCHEME_SLOT_TOKENS = {
    "dk1": "text",
    "dk2": "muted_text",
    "lt1": "background",
    "lt2": "surface",
    "bg1": "background",
    "bg2": "surface",
    "tx1": "text",
    "tx2": "muted_text",
    "accent1": "primary",
    "accent2": "accent",
    "hlink": "accent",
    "folHlink": "primary",
}


@dataclass(frozen=True)
class ThemeLock:
    theme_id: str
    resolved_colors_sha256: str
    brand_primary: str | None = None
    brand_accent: str | None = None
    brand_background: str | None = None
    energy_class: str = _DEFAULT_ENERGY_CLASS

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "theme_id": self.theme_id,
            "resolved_colors_sha256": self.resolved_colors_sha256,
            "energy_class": self.energy_class,
        }
        brand = {
            key: value
            for key, value in (
                ("primary", self.brand_primary),
                ("accent", self.brand_accent),
                ("background", self.brand_background),
            )
            if value is not None
        }
        if brand:
            payload["brand"] = brand
        return payload


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _normalize_hex(value: str, field: str) -> str:
    if not isinstance(value, str) or HEX_COLOR.fullmatch(value) is None:
        raise ThemeRestyleError(f"THEME_LOCK_COLOR_INVALID: {field}")
    return value.upper()


def _normalize_energy_class(value: Any) -> str:
    if value is None:
        return _DEFAULT_ENERGY_CLASS
    if not isinstance(value, str) or value not in _ENERGY_CLASSES:
        raise ThemeRestyleError("THEME_LOCK_ENERGY_CLASS_INVALID")
    return value


def _relative_luminance(value: str) -> float:
    channels = []
    for index in (1, 3, 5):
        channel = int(value[index : index + 2], 16) / 255
        channels.append(
            channel / 12.92
            if channel <= 0.04045
            else ((channel + 0.055) / 1.055) ** 2.4
        )
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _saturation(value: str) -> float:
    red, green, blue = (
        int(value[index : index + 2], 16) / 255 for index in (1, 3, 5)
    )
    maximum = max(red, green, blue)
    minimum = min(red, green, blue)
    if maximum <= 0:
        return 0.0
    return (maximum - minimum) / maximum


def theme_colors_digest(theme_id: str, colors: Mapping[str, str]) -> str:
    payload = {
        "theme_id": theme_id,
        "colors": {key: colors[key] for key in sorted(colors)},
    }
    encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def resolve_theme_colors(lock: ThemeLock) -> dict[str, str]:
    if lock.theme_id not in THEME_IDS:
        raise ThemeRestyleError(f"THEME_LOCK_UNKNOWN: {lock.theme_id}")
    brand = BrandOverrides(
        primary=lock.brand_primary,
        accent=lock.brand_accent,
        background=lock.brand_background,
    )
    resolved = resolve_theme(lock.theme_id, brand, installed_fonts=set())
    return dict(resolved.colors)


def compile_theme_lock(
    theme_id: str,
    *,
    brand: Mapping[str, str] | None = None,
    energy_class: str | None = None,
) -> ThemeLock:
    if theme_id not in THEME_IDS:
        raise ThemeRestyleError(f"THEME_LOCK_UNKNOWN: {theme_id}")
    brand_values = dict(brand or {})
    unexpected = set(brand_values) - set(_BRAND_FIELDS)
    if unexpected:
        raise ThemeRestyleError(
            "THEME_LOCK_BRAND_FIELD_INVALID: " + ",".join(sorted(unexpected))
        )
    normalized = {
        field: _normalize_hex(str(brand_values[field]), field)
        for field in _BRAND_FIELDS
        if field in brand_values
    }
    resolved_energy = _normalize_energy_class(energy_class)
    lock = ThemeLock(
        theme_id=theme_id,
        resolved_colors_sha256="",
        brand_primary=normalized.get("primary"),
        brand_accent=normalized.get("accent"),
        brand_background=normalized.get("background"),
        energy_class=resolved_energy,
    )
    colors = resolve_theme_colors(lock)
    return ThemeLock(
        theme_id=theme_id,
        resolved_colors_sha256=theme_colors_digest(theme_id, colors),
        brand_primary=lock.brand_primary,
        brand_accent=lock.brand_accent,
        brand_background=lock.brand_background,
        energy_class=resolved_energy,
    )


def theme_lock_from_payload(payload: Mapping[str, Any] | None) -> ThemeLock | None:
    if payload is None:
        return None
    if not isinstance(payload, Mapping):
        raise ThemeRestyleError("THEME_LOCK_INVALID")
    allowed = {"theme_id", "resolved_colors_sha256", "brand", "energy_class"}
    if set(payload) - allowed:
        raise ThemeRestyleError("THEME_LOCK_FIELD_INVALID")
    theme_id = payload.get("theme_id")
    digest = payload.get("resolved_colors_sha256")
    if not isinstance(theme_id, str) or theme_id not in THEME_IDS:
        raise ThemeRestyleError("THEME_LOCK_UNKNOWN")
    if not isinstance(digest, str) or len(digest) != 64:
        raise ThemeRestyleError("THEME_LOCK_DIGEST_INVALID")
    brand_payload = payload.get("brand")
    brand: dict[str, str] = {}
    if brand_payload is not None:
        if not isinstance(brand_payload, Mapping):
            raise ThemeRestyleError("THEME_LOCK_BRAND_INVALID")
        unexpected = set(brand_payload) - set(_BRAND_FIELDS)
        if unexpected:
            raise ThemeRestyleError(
                "THEME_LOCK_BRAND_FIELD_INVALID: " + ",".join(sorted(unexpected))
            )
        for field in _BRAND_FIELDS:
            value = brand_payload.get(field)
            if value is None:
                continue
            brand[field] = _normalize_hex(str(value), field)
    lock = ThemeLock(
        theme_id=theme_id,
        resolved_colors_sha256=digest.lower(),
        brand_primary=brand.get("primary"),
        brand_accent=brand.get("accent"),
        brand_background=brand.get("background"),
        energy_class=_normalize_energy_class(payload.get("energy_class")),
    )
    resolve_locked_theme_colors(lock)
    return lock


def resolve_locked_theme_colors(lock: ThemeLock) -> dict[str, str]:
    colors = resolve_theme_colors(lock)
    digest = theme_colors_digest(lock.theme_id, colors)
    if digest != lock.resolved_colors_sha256.lower():
        raise ThemeRestyleError("THEME_DIGEST_DRIFT")
    return colors


def restyle_hex(
    source: str,
    colors: Mapping[str, str],
    *,
    energy_class: str = _DEFAULT_ENERGY_CLASS,
) -> str:
    """Map one source hex onto locked tokens, discarding chromatic hue."""

    resolved_energy = _normalize_energy_class(energy_class)
    normalized = _normalize_hex(source, "source")
    saturation = _saturation(normalized)
    luminance = _relative_luminance(normalized)
    if saturation < _NEUTRAL_SATURATION:
        if luminance >= _SURFACE_LUMINANCE:
            return colors["background"]
        if luminance >= _PAPER_LUMINANCE:
            return colors["surface"]
        if luminance <= _INK_LUMINANCE:
            return colors["text"]
        return colors["muted_text"]
    if luminance <= _PRIMARY_LUMINANCE:
        return colors["primary"]
    if luminance <= _ACCENT_LUMINANCE:
        return colors["accent"]
    if resolved_energy == "brand-fill":
        return colors["accent"]
    return mix_color(colors["accent"], colors["surface"], _RESTRAINED_LIGHT_MIX)


def _scheme_slot_color(
    slot: str,
    colors: Mapping[str, str],
    *,
    energy_class: str = _DEFAULT_ENERGY_CLASS,
) -> str:
    token = _SCHEME_SLOT_TOKENS.get(slot)
    if token is not None:
        return colors[token]
    if slot == "accent3":
        return mix_color(colors["primary"], colors["accent"], 0.35)
    if slot == "accent4":
        if energy_class == "brand-fill":
            return colors["accent"]
        return mix_color(colors["accent"], colors["surface"], _RESTRAINED_LIGHT_MIX)
    if slot == "accent5":
        return colors["positive"]
    if slot == "accent6":
        return mix_color(colors["primary"], colors["text"], 0.18)
    return colors["primary"]


def _set_color_node(node: ET.Element, hex_color: str) -> None:
    value = hex_color[1:]
    name = _local_name(node.tag)
    if name == "srgbClr":
        current = node.get("val")
        suffix = current[6:] if current and len(current) > 6 else ""
        node.set("val", value + suffix)
        return
    if name == "sysClr":
        current = node.get("lastClr")
        if current:
            suffix = current[6:] if len(current) > 6 else ""
            node.set("lastClr", value + suffix)


def _restyle_clr_scheme(
    scheme: ET.Element,
    colors: Mapping[str, str],
    *,
    energy_class: str = _DEFAULT_ENERGY_CLASS,
) -> None:
    for slot_node in list(scheme):
        slot = _local_name(slot_node.tag)
        token = _scheme_slot_color(slot, colors, energy_class=energy_class)
        for color_node in slot_node.iter():
            name = _local_name(color_node.tag)
            if name in {"srgbClr", "sysClr"}:
                _set_color_node(color_node, token)


def _walk_restyle(
    node: ET.Element,
    colors: Mapping[str, str],
    *,
    in_blip: bool,
    in_scheme: bool = False,
    energy_class: str = _DEFAULT_ENERGY_CLASS,
) -> None:
    name = _local_name(node.tag)
    nested_blip = in_blip or name in {"blipFill", "blip"}
    nested_scheme = in_scheme or name == "clrScheme"
    if name == "clrScheme" and not in_scheme:
        _restyle_clr_scheme(node, colors, energy_class=energy_class)
    elif not nested_blip and not nested_scheme and name in {"srgbClr", "sysClr"}:
        if name == "srgbClr":
            current = node.get("val")
            if current and len(current) >= 6:
                mapped = restyle_hex(
                    "#" + current[:6], colors, energy_class=energy_class,
                )
                _set_color_node(node, mapped)
        else:
            current = node.get("lastClr")
            if current and len(current) >= 6:
                mapped = restyle_hex(
                    "#" + current[:6], colors, energy_class=energy_class,
                )
                _set_color_node(node, mapped)
    for child in list(node):
        _walk_restyle(
            child,
            colors,
            in_blip=nested_blip,
            in_scheme=nested_scheme,
            energy_class=energy_class,
        )


_SLIDE_EMU = 12192000 * 6858000
_SLIDE_HEIGHT_EMU = 6858000
_LARGE_PIC_FRACTION = 0.40
_DECORATIVE_PIC_FRACTION = 0.08
_DECORATIVE_HEIGHT_FRACTION = 0.45
_WASH_LUM_OFF = 45000
_COLOR_EFFECTS = frozenset({"duotone", "clrChange", "grayscl", "biLevel"})
_LOCKED_DUOTONE_SCHEME = frozenset({"accent1", "accent2"})
_WASH_MODIFIERS = frozenset({"lumOff", "lumMod"})


def _pic_extent(pic: ET.Element) -> tuple[int, int]:
    for node in pic.iter():
        if _local_name(node.tag) == "ext" and node.get("cx") and node.get("cy"):
            try:
                return int(node.get("cx", "0")), int(node.get("cy", "0"))
            except ValueError:
                return 0, 0
    return 0, 0


def _pic_extent_area(pic: ET.Element) -> int:
    width, height = _pic_extent(pic)
    return width * height


def _blip_has_color_effect(blip: ET.Element) -> bool:
    return any(_local_name(child.tag) in _COLOR_EFFECTS for child in list(blip))


def _blip_duotone(blip: ET.Element) -> ET.Element | None:
    for child in list(blip):
        if _local_name(child.tag) == "duotone":
            return child
    return None


def _iter_pictures(root: ET.Element) -> list[tuple[ET.Element, ET.Element]]:
    pairs: list[tuple[ET.Element, ET.Element]] = []
    for pic in root.iter():
        if _local_name(pic.tag) != "pic":
            continue
        for node in pic.iter():
            if _local_name(node.tag) == "blip":
                pairs.append((pic, node))
                break
    return pairs


def _dml_ns(node: ET.Element) -> str:
    if node.tag.startswith("{"):
        return node.tag.split("}")[0][1:]
    return "http://schemas.openxmlformats.org/drawingml/2006/main"


def _set_locked_duotone(duotone: ET.Element, ns: str) -> None:
    """Replace picture recolor stops with locked theme accent + white.

    Source templates often ship a weak duotone plus shade/satMod. Leaving those
    modifiers makes PowerPoint look like no 颜色变换 ran.
    """

    for child in list(duotone):
        duotone.remove(child)
    scheme = ET.SubElement(duotone, f"{{{ns}}}schemeClr")
    scheme.set("val", "accent1")
    preset = ET.SubElement(duotone, f"{{{ns}}}prstClr")
    preset.set("val", "white")


def _make_locked_duotone(ns: str) -> ET.Element:
    duotone = ET.Element(f"{{{ns}}}duotone")
    _set_locked_duotone(duotone, ns)
    return duotone


def _is_decorative_picture_slide(pictures: list[tuple[ET.Element, ET.Element]]) -> bool:
    """Only restyle picture recolor on slides that already use duotone chrome.

    A cover photograph plus a small logo is not decorative chrome. Treating
    any two-picture slide as decorative would tint locked photographs.
    """

    return any(_blip_duotone(blip) is not None for _, blip in pictures)


def _is_decorative_picture(pic: ET.Element) -> bool:
    width, height = _pic_extent(pic)
    area = width * height
    if area >= int(_SLIDE_EMU * _DECORATIVE_PIC_FRACTION):
        return True
    return height >= int(_SLIDE_HEIGHT_EMU * _DECORATIVE_HEIGHT_FRACTION)


def _neutralize_washed_accent_fills(root: ET.Element) -> None:
    """Keep brand lights readable. Source beams often mix 90% white via lumOff."""

    for node in root.iter():
        if _local_name(node.tag) != "schemeClr" or node.get("val") not in _LOCKED_DUOTONE_SCHEME:
            continue
        wash = 0
        for child in list(node):
            if _local_name(child.tag) != "lumOff":
                continue
            try:
                wash = int(child.get("val") or "0")
            except ValueError:
                wash = 0
        if wash < _WASH_LUM_OFF:
            continue
        for child in list(node):
            if _local_name(child.tag) in _WASH_MODIFIERS:
                node.remove(child)


def _inject_decorative_duotone(root: ET.Element) -> None:
    """Tint template chrome bitmaps; photographs without decorative siblings stay.

    Pixel bytes are never rewritten. Existing non-theme or washed duotone stops
    are replaced so Picture Color actually reads as the locked theme.
    """

    pictures = _iter_pictures(root)
    if not pictures:
        return
    decorative_slide = _is_decorative_picture_slide(pictures)
    if not decorative_slide:
        return
    ns = _dml_ns(pictures[0][1])
    for pic, blip in pictures:
        duotone = _blip_duotone(blip)
        if duotone is not None:
            _set_locked_duotone(duotone, ns)
            continue
        if _blip_has_color_effect(blip):
            continue
        if not _is_decorative_picture(pic) and _pic_extent_area(pic) < int(_SLIDE_EMU * _LARGE_PIC_FRACTION):
            continue
        blip.insert(0, _make_locked_duotone(ns))


_RING_GEOMS = frozenset({"ellipse", "ring", "donut", "arc", "pie", "chord", "frame"})
_GENERIC_DISPLAY_FACES = frozenset({
    "腾讯体",
    "微软雅黑",
    "microsoft yahei",
    "microsoft yahei ui",
    "arial",
    "calibri",
    "等线",
    "dengxian",
    "+mj-ea",
    "+mn-ea",
    "+mj-lt",
    "+mn-lt",
    "+mj-cs",
    "+mn-cs",
})
_CJK_CHAR = re.compile(r"^[\u4e00-\u9fff]$")
_COVER_HERO_MIN_SZ = 4800
_TITLE_MIN_SZ = 2800
_WATERMARK_MIN_SZ = 7200
_DARK_FILL_LUMINANCE = 0.45
_MIN_CONTRAST = 4.5
_OVERLAP_FRACTION = 0.55
_PML_SHAPE_TAGS = frozenset({"sp", "pic", "grpSp", "cxnSp"})


def _contrast_ratio(first: str, second: str) -> float:
    high, low = sorted(
        (_relative_luminance(first), _relative_luminance(second)), reverse=True
    )
    return (high + 0.05) / (low + 0.05)


def _on_fill(fill: str) -> str:
    return max(("#000000", "#FFFFFF"), key=lambda color: _contrast_ratio(color, fill))


def _color_node_hex(node: ET.Element, colors: Mapping[str, str]) -> str | None:
    name = _local_name(node.tag)
    if name == "srgbClr":
        current = node.get("val")
        if current and len(current) >= 6:
            return "#" + current[:6].upper()
        return None
    if name == "sysClr":
        current = node.get("lastClr")
        if current and len(current) >= 6:
            return "#" + current[:6].upper()
        return None
    if name == "schemeClr":
        slot = node.get("val")
        if not slot:
            return None
        return _scheme_slot_color(slot, colors)
    return None


def _first_fill_hex(container: ET.Element, colors: Mapping[str, str]) -> str | None:
    hexes: list[str] = []
    for node in container.iter():
        resolved = _color_node_hex(node, colors)
        if resolved is not None:
            hexes.append(resolved)
    if not hexes:
        return None
    return min(hexes, key=_relative_luminance)


def _sp_pr(shape: ET.Element) -> ET.Element | None:
    for child in list(shape):
        if _local_name(child.tag) == "spPr":
            return child
    return None


def _tx_body(shape: ET.Element) -> ET.Element | None:
    for child in list(shape):
        if _local_name(child.tag) == "txBody":
            return child
    return None


def _shape_box(shape: ET.Element) -> tuple[int, int, int, int] | None:
    sp_pr = _sp_pr(shape)
    if sp_pr is None:
        return None
    x_off = y_off = width = height = None
    for node in sp_pr.iter():
        name = _local_name(node.tag)
        if name == "off" and node.get("x") is not None and node.get("y") is not None:
            try:
                x_off, y_off = int(node.get("x", "0")), int(node.get("y", "0"))
            except ValueError:
                return None
        if name == "ext" and node.get("cx") is not None and node.get("cy") is not None:
            try:
                width, height = int(node.get("cx", "0")), int(node.get("cy", "0"))
            except ValueError:
                return None
    if None in (x_off, y_off, width, height):
        return None
    return x_off, y_off, width, height


def _boxes_overlap(
    first: tuple[int, int, int, int],
    second: tuple[int, int, int, int],
) -> float:
    ax, ay, aw, ah = first
    bx, by, bw, bh = second
    x1, y1 = max(ax, bx), max(ay, by)
    x2, y2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    intersection = (x2 - x1) * (y2 - y1)
    text_area = max(aw * ah, 1)
    return intersection / text_area


def _direct_paint_child(sp_pr: ET.Element) -> ET.Element | None:
    """Return the shape's face paint. Strokes and shadows are not the text backdrop."""

    for child in list(sp_pr):
        name = _local_name(child.tag)
        if name in {"noFill", "solidFill", "gradFill", "pattFill"}:
            return child
    return None


def _shape_fill_hex(shape: ET.Element, colors: Mapping[str, str]) -> str | None:
    sp_pr = _sp_pr(shape)
    if sp_pr is None:
        return None
    paint = _direct_paint_child(sp_pr)
    if paint is None or _local_name(paint.tag) == "noFill":
        return None
    return _first_fill_hex(paint, colors)


def _iter_text_style_nodes(shape: ET.Element) -> list[ET.Element]:
    body = _tx_body(shape)
    if body is None:
        return []
    return [
        node
        for node in body.iter()
        if _local_name(node.tag) in {"rPr", "defRPr"}
    ]


def _shape_text(shape: ET.Element) -> str:
    return "".join(
        (node.text or "")
        for node in shape.iter()
        if _local_name(node.tag) == "t"
    )


def _shape_max_sz(shape: ET.Element) -> int:
    maximum = 0
    for node in _iter_text_style_nodes(shape):
        raw = node.get("sz")
        if not raw:
            continue
        try:
            maximum = max(maximum, int(raw))
        except ValueError:
            continue
    return maximum


def _set_solid_fill(parent: ET.Element, hex_color: str, ns: str) -> None:
    for child in list(parent):
        if _local_name(child.tag) in {"gradFill", "solidFill", "pattFill", "noFill"}:
            parent.remove(child)
    solid = ET.Element(f"{{{ns}}}solidFill")
    srgb = ET.SubElement(solid, f"{{{ns}}}srgbClr")
    srgb.set("val", hex_color[1:].upper())
    insert_at = 0
    for index, child in enumerate(list(parent)):
        if _local_name(child.tag) in {"ln", "effectLst", "latin", "ea", "cs", "sym", "hlinkClick"}:
            insert_at = index
            break
        insert_at = index + 1
    parent.insert(insert_at, solid)


def _is_cheap_hero_gradient(node: ET.Element, colors: Mapping[str, str]) -> bool:
    if _local_name(node.tag) != "gradFill":
        return False
    stops = [
        _color_node_hex(child, colors)
        for gs in node.iter()
        if _local_name(gs.tag) == "gs"
        for child in list(gs)
    ]
    resolved = [stop for stop in stops if stop is not None]
    if len(resolved) < 2:
        return False
    luminances = [_relative_luminance(stop) for stop in resolved]
    return max(luminances) >= _PAPER_LUMINANCE and min(luminances) <= _ACCENT_LUMINANCE


def _solidify_hero_title_fills(
    root: ET.Element,
    colors: Mapping[str, str],
    *,
    narrative_role: str | None,
) -> None:
    """Replace cheap white-to-brand title gradients with a solid readable fill."""

    ns = _dml_ns(root)
    cover = (narrative_role or "").casefold() == "cover"
    for shape in root.iter():
        if _local_name(shape.tag) != "sp":
            continue
        size = _shape_max_sz(shape)
        if size < (_COVER_HERO_MIN_SZ if cover else _TITLE_MIN_SZ * 2):
            continue
        for style in _iter_text_style_nodes(shape):
            for child in list(style):
                if not _is_cheap_hero_gradient(child, colors):
                    continue
                fill = "#FFFFFF" if cover else colors["primary"]
                _set_solid_fill(style, fill, ns)
                break


def _set_run_typeface(style: ET.Element, face: str, ns: str) -> None:
    for tag in ("latin", "ea", "cs"):
        element = None
        for child in list(style):
            if _local_name(child.tag) == tag:
                element = child
                break
        if element is None:
            element = ET.SubElement(style, f"{{{ns}}}{tag}")
        element.set("typeface", face)
        element.attrib.pop("panose", None)


def _display_face_for_run(*, size: int, narrative_role: str | None) -> str | None:
    cover = (narrative_role or "").casefold() == "cover"
    if cover and size >= _COVER_HERO_MIN_SZ:
        return DISPLAY_FACE_COVER
    if size >= _WATERMARK_MIN_SZ:
        return DISPLAY_FACE_COVER
    if size >= _TITLE_MIN_SZ:
        return DISPLAY_FACE_TITLE
    return None


def _apply_display_faces(root: ET.Element, *, narrative_role: str | None) -> None:
    ns = _dml_ns(root)
    for node in root.iter():
        name = _local_name(node.tag)
        if name == "majorFont":
            for child in node.iter():
                if _local_name(child.tag) in {"latin", "ea", "cs"}:
                    child.set("typeface", DISPLAY_FACE_COVER)
                    child.attrib.pop("panose", None)
            continue
        if name == "minorFont":
            for child in node.iter():
                if _local_name(child.tag) == "ea":
                    child.set("typeface", DISPLAY_FACE_FALLBACK)
                    child.attrib.pop("panose", None)
            continue
        if name not in {"rPr", "defRPr"}:
            continue
        raw = node.get("sz")
        try:
            size = int(raw) if raw else 0
        except ValueError:
            size = 0
        face = _display_face_for_run(size=size, narrative_role=narrative_role)
        if face is None:
            continue
        current_faces = {
            child.get("typeface", "")
            for child in node.iter()
            if _local_name(child.tag) in {"latin", "ea", "cs"} and child.get("typeface")
        }
        current_folded = {value.casefold() for value in current_faces}
        # Keep a template's own display face (夏行楷 / 龙吟体 / 流云楷 / 金刚体).
        # Only rewrite generic UI faces.
        if current_faces and not current_folded <= _GENERIC_DISPLAY_FACES:
            continue
        _set_run_typeface(node, face, ns)


def _promote_beam_and_ring_chrome(root: ET.Element, colors: Mapping[str, str]) -> None:
    """Map leftover accent2 / accent-green beams onto locked primary.

    The small lighthouse side beam is often shorter than the decorative-height
    floor, so a tall-only rule leaves it on accent (#0F766E) after restyle.
    """

    primary = colors["primary"].lstrip("#").upper()
    accent = colors["accent"].lstrip("#").upper()
    for shape in root.iter():
        if _local_name(shape.tag) not in {"sp", "cxnSp"}:
            continue
        sp_pr = _sp_pr(shape)
        if sp_pr is None:
            continue
        geoms = {
            node.get("prst")
            for node in sp_pr.iter()
            if _local_name(node.tag) == "prstGeom" and node.get("prst")
        }
        has_custom = any(_local_name(node.tag) == "custGeom" for node in sp_pr.iter())
        text = _shape_text(shape).strip()
        box = _shape_box(shape)
        tall_beam = bool(
            has_custom
            and not text
            and box is not None
            and box[3] >= int(_SLIDE_HEIGHT_EMU * _DECORATIVE_HEIGHT_FRACTION)
            and (
                int(box[2]) >= int(int(box[3]) * 1.2)
                or int(box[3]) >= int(int(box[2]) * 1.2)
            )
        )
        # Only compact elongated wedges are lighthouse side beams. A large
        # custom triangle (pyramid, radial card) must keep accent energy.
        side_beam = False
        if has_custom and not text and box is not None:
            width, height = int(box[2]), int(box[3])
            area = width * height
            small = area <= int(_SLIDE_EMU * 0.08)
            elongated = width >= int(height * 1.2) or height >= int(width * 1.2)
            side_beam = bool(small and elongated)
        if not (geoms & _RING_GEOMS) and not tall_beam and not side_beam:
            continue
        for node in sp_pr.iter():
            if _local_name(node.tag) == "schemeClr" and node.get("val") == "accent2":
                node.set("val", "accent1")
            if _local_name(node.tag) == "srgbClr":
                current = (node.get("val") or "").upper()
                if current == accent:
                    node.set("val", primary)


def _apply_contrast_safe_text(root: ET.Element, colors: Mapping[str, str]) -> None:
    """Keep text readable on restyled dark fills, pills, bars, tags and chrome."""

    trees = [node for node in root.iter() if _local_name(node.tag) == "spTree"]
    if not trees:
        return
    ns = _dml_ns(root)
    for tree in trees:
        shapes = [
            child
            for child in list(tree)
            if _local_name(child.tag) in _PML_SHAPE_TAGS
        ]
        records: list[dict[str, Any]] = []
        for shape in shapes:
            records.append(
                {
                    "shape": shape,
                    "box": _shape_box(shape),
                    "fill": _shape_fill_hex(shape, colors),
                    "text": _shape_text(shape),
                    "styles": _iter_text_style_nodes(shape),
                }
            )
        for record in records:
            if not record["styles"]:
                continue
            text_hex = None
            for style in record["styles"]:
                text_hex = _first_fill_hex(style, colors)
                if text_hex is not None:
                    break
            if text_hex is None:
                text_hex = colors["text"]
            fill = record["fill"]
            box = record["box"]
            if (
                fill is None or _relative_luminance(fill) >= _DARK_FILL_LUMINANCE
            ) and box is not None:
                best_overlap = 0.0
                overlay = None
                for other in records:
                    other_fill = other["fill"]
                    other_box = other["box"]
                    if other["shape"] is record["shape"] or other_fill is None or other_box is None:
                        continue
                    if _relative_luminance(other_fill) >= _DARK_FILL_LUMINANCE:
                        continue
                    overlap = _boxes_overlap(box, other_box)
                    if overlap > best_overlap:
                        best_overlap = overlap
                        overlay = other_fill
                if overlay is not None and best_overlap >= _OVERLAP_FRACTION:
                    fill = overlay
            if fill is None:
                continue
            if (
                _relative_luminance(fill) >= _DARK_FILL_LUMINANCE
                and _contrast_ratio(text_hex, fill) >= _MIN_CONTRAST
            ):
                continue
            if _contrast_ratio(text_hex, fill) >= _MIN_CONTRAST:
                continue
            readable = _on_fill(fill)
            for style in record["styles"]:
                _set_solid_fill(style, readable, ns)


def _is_watermark_shape(shape: ET.Element) -> bool:
    if _local_name(shape.tag) != "sp":
        return False
    size = _shape_max_sz(shape)
    if size < _WATERMARK_MIN_SZ:
        return False
    compact = "".join(_shape_text(shape).split())
    if not compact:
        return True
    if _CJK_CHAR.fullmatch(compact):
        return True
    return len(compact) <= 8


def _raise_watermark_shapes(root: ET.Element) -> None:
    """Keep large decorative glyphs above illustrations (later siblings paint last)."""

    for tree in root.iter():
        if _local_name(tree.tag) != "spTree":
            continue
        watermarks = [
            child
            for child in list(tree)
            if _is_watermark_shape(child)
        ]
        for child in watermarks:
            tree.remove(child)
            tree.append(child)


def _paint_large_brand_fills(
    root: ET.Element,
    colors: Mapping[str, str],
    *,
    energy_class: str,
    narrative_role: str | None,
) -> None:
    """Lay locked primary/accent onto large unlabeled vector chrome.

    White or near-white cards stay paper under ``restrained``. ``brand-fill``
    paints large unlabeled fills so the locked palette can actually occupy
    the page. Photograph pixels are not rewritten.
    """

    if energy_class != "brand-fill":
        return
    ns = _dml_ns(root)
    cover = (narrative_role or "").casefold() == "cover"
    max_fraction = (
        _BRAND_FILL_COVER_MAX_FRACTION if cover else _BRAND_FILL_BODY_MAX_FRACTION
    )
    tokens = (colors["primary"], colors["accent"])
    painted = 0
    for shape in root.iter():
        if _local_name(shape.tag) not in {"sp", "cxnSp"}:
            continue
        if _shape_text(shape).strip():
            continue
        sp_pr = _sp_pr(shape)
        if sp_pr is None:
            continue
        box = _shape_box(shape)
        if box is None:
            continue
        fraction = int(box[2]) * int(box[3]) / float(_SLIDE_EMU)
        if fraction < _BRAND_FILL_MIN_FRACTION or fraction > max_fraction:
            continue
        fill = _shape_fill_hex(shape, colors)
        if fill is None:
            continue
        if (
            _relative_luminance(fill) < _PAPER_LUMINANCE
            and _saturation(fill) >= _NEUTRAL_SATURATION
        ):
            continue
        _set_solid_fill(sp_pr, tokens[painted % 2], ns)
        painted += 1


def apply_theme_restyle(
    xml_bytes: bytes,
    colors: Mapping[str, str],
    *,
    narrative_role: str | None = None,
    energy_class: str | None = None,
) -> bytes:
    """Restyle DrawingML/PML XML. Photograph pixels are skipped; chrome is not."""

    resolved_energy = _normalize_energy_class(energy_class)
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ThemeRestyleError(f"THEME_RESTYLE_XML_INVALID: {exc}") from exc
    _walk_restyle(root, colors, in_blip=False, energy_class=resolved_energy)
    _neutralize_washed_accent_fills(root)
    _promote_beam_and_ring_chrome(root, colors)
    _inject_decorative_duotone(root)
    _solidify_hero_title_fills(root, colors, narrative_role=narrative_role)
    _paint_large_brand_fills(
        root,
        colors,
        energy_class=resolved_energy,
        narrative_role=narrative_role,
    )
    _apply_display_faces(root, narrative_role=narrative_role)
    _apply_contrast_safe_text(root, colors)
    _raise_watermark_shapes(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def part_is_theme_restyle_target(part_name: str) -> bool:
    normalised = part_name.replace("\\", "/")
    lower = normalised.lower()
    if not lower.endswith(".xml"):
        return False
    if "/charts/" in lower or "/embeddings/" in lower:
        return False
    return any(
        token in normalised
        for token in (
            "/slideLayouts/",
            "/slideMasters/",
            "/theme/",
            "/notesMasters/",
        )
    ) or normalised.startswith("ppt/theme/")
