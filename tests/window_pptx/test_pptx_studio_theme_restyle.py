from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_ROOT = REPO_ROOT / "skills" / "owned" / "pptx-studio" / "scripts"
sys.path.insert(0, str(SCRIPT_ROOT))

from window_pptx.theme_restyle import (  # noqa: E402
    DISPLAY_FACE_COVER,
    DISPLAY_FACE_TITLE,
    ThemeRestyleError,
    apply_theme_restyle,
    compile_theme_lock,
    restyle_hex,
    resolve_locked_theme_colors,
    theme_lock_from_payload,
)
from window_pptx.themes import mix_color, resolve_theme  # noqa: E402

PML = "http://schemas.openxmlformats.org/presentationml/2006/main"
DML = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _slide_xml(*, fill: str, photo: str) -> bytes:
    return (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="shape"/></p:nvSpPr>'
        f'<p:spPr><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill></p:spPr></p:sp>'
        '<p:pic><p:nvPicPr><p:cNvPr id="3" name="photo"/></p:nvPicPr>'
        '<p:blipFill><a:blip r:embed="rId2"/><a:clrChange>'
        f'<a:clrFrom><a:srgbClr val="{photo}"/></a:clrFrom>'
        "</a:clrChange></p:blipFill></p:pic>"
        "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")


def test_restyle_discards_source_hue_onto_locked_primary() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    mapped = restyle_hex("#135000", colors)
    assert mapped == colors["primary"]
    assert mapped != "#135000"


def test_restyle_skips_blip_fill_and_paints_vector_fill() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    restyled = apply_theme_restyle(
        _slide_xml(fill="135000", photo="FF0000"),
        colors,
    )
    assert colors["primary"][1:].encode("ascii") in restyled
    assert b'val="FF0000"' in restyled
    assert b'val="135000"' not in restyled


def test_theme_digest_drift_fails_closed() -> None:
    lock = compile_theme_lock("executive-light")
    payload = lock.to_dict()
    payload["resolved_colors_sha256"] = "0" * 64
    with pytest.raises(ThemeRestyleError, match="THEME_DIGEST_DRIFT"):
        theme_lock_from_payload(payload)


def test_brand_override_is_pinned_in_digest() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    resolved = resolve_theme("executive-light", installed_fonts=set())
    assert lock.brand_primary == "#1F4FA9"
    assert lock.brand_accent == "#0F766E"
    assert colors["primary"] == "#1F4FA9"
    assert colors["accent"] == "#0F766E"
    assert colors["primary"] != resolved.colors["primary"]
    again = theme_lock_from_payload(lock.to_dict())
    assert again is not None
    assert again.resolved_colors_sha256 == lock.resolved_colors_sha256


def _pic(*, pic_id: str, embed: str, cx: int, cy: int, extra: str = "") -> str:
    return (
        f'<p:pic><p:nvPicPr><p:cNvPr id="{pic_id}" name="pic{pic_id}"/></p:nvPicPr>'
        f'<p:blipFill><a:blip r:embed="{embed}">{extra}</a:blip></p:blipFill>'
        f'<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/>'
        "</a:xfrm></p:spPr></p:pic>"
    )


def test_restyle_injects_duotone_on_decorative_sibling_blip() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        + _pic(
            pic_id="6",
            embed="rId2",
            cx="1000000",
            cy="1000000",
            extra='<a:duotone><a:schemeClr val="accent2"/><a:prstClr val="white"/></a:duotone>',
        )
        + _pic(pic_id="25", embed="rId3", cx="12192000", cy="6858000")
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert restyled.count(b"duotone") >= 4
    assert b'r:embed="rId3"' in restyled or b'embed="rId3"' in restyled
    assert b'val="accent1"' in restyled
    assert b'shade' not in restyled


def test_restyle_rewrites_washed_source_duotone_to_locked_stops() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        + _pic(
            pic_id="5",
            embed="rId8",
            cx="2360612",
            cy="6537326",
            extra=(
                '<a:duotone><a:schemeClr val="accent2">'
                '<a:shade val="45000"/><a:satMod val="135000"/></a:schemeClr>'
                '<a:prstClr val="white"/></a:duotone>'
            ),
        )
        + _pic(pic_id="24", embed="rId4", cx="12192000", cy="6858000")
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert b'shade val="45000"' not in restyled
    assert b'satMod val="135000"' not in restyled
    assert restyled.count(b'val="accent1"') >= 2
    assert restyled.count(b"duotone") >= 4


def test_restyle_strips_washed_accent_light_fill() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree><p:sp><p:nvSpPr><p:cNvPr id='27' name='beam'/></p:nvSpPr>"
        "<p:spPr><a:solidFill><a:schemeClr val='accent2'>"
        "<a:lumMod val='10000'/><a:lumOff val='90000'/><a:alpha val='67000'/>"
        "</a:schemeClr></a:solidFill></p:spPr></p:sp></p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert b'lumOff val="90000"' not in restyled
    assert b'lumMod val="10000"' not in restyled
    assert b'alpha val="67000"' in restyled
    assert b'val="accent2"' in restyled


def test_restyle_maps_short_lighthouse_side_beam_to_primary() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="27",
            name="side-beam",
            x="9000000",
            y="400000",
            cx="1800000",
            cy="2200000",
            sp_pr=(
                "<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>"
                "<a:rect l='l' t='t' r='r' b='b'/><a:pathLst/></a:custGeom>"
                "<a:solidFill><a:schemeClr val='accent2'/></a:solidFill>"
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors, narrative_role="section")
    assert b'val="accent2"' not in restyled
    assert b'val="accent1"' in restyled


def test_restyle_keeps_accent_on_large_custom_triangle() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="9",
            name="pyramid-tier",
            x="7000000",
            y="800000",
            cx="4800000",
            cy="4200000",
            sp_pr=(
                "<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>"
                "<a:rect l='l' t='t' r='r' b='b'/><a:pathLst/></a:custGeom>"
                "<a:solidFill><a:schemeClr val='accent2'/></a:solidFill>"
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors, narrative_role="comparison")
    assert b'val="accent2"' in restyled


def test_restyle_injects_duotone_on_tall_decorative_sibling() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        + _pic(
            pic_id="6",
            embed="rId2",
            cx="1000000",
            cy="1000000",
            extra='<a:duotone><a:schemeClr val="accent2"/><a:prstClr val="white"/></a:duotone>',
        )
        + _pic(pic_id="5", embed="rId8", cx="2360612", cy="6537326")
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert restyled.count(b"duotone") >= 4
    assert b'r:embed="rId8"' in restyled or b'embed="rId8"' in restyled


def test_restyle_does_not_duotone_a_lone_photograph() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        + _pic(pic_id="2", embed="rId2", cx="12192000", cy="6858000")
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert b"duotone" not in restyled


def test_restyle_does_not_duotone_a_photograph_beside_a_logo() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        + _pic(pic_id="1", embed="rId1", cx="800000", cy="800000")
        + _pic(pic_id="2", embed="rId2", cx="12192000", cy="6858000")
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert b"duotone" not in restyled


def test_theme_clr_scheme_slots_map_to_tokens() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    theme_xml = (
        f'<a:theme xmlns:a="{DML}"><a:themeElements><a:clrScheme name="Office">'
        '<a:dk1><a:srgbClr val="000000"/></a:dk1>'
        '<a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
        '<a:accent1><a:srgbClr val="135000"/></a:accent1>'
        '<a:accent2><a:srgbClr val="EDCA6C"/></a:accent2>'
        "</a:clrScheme></a:themeElements></a:theme>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(theme_xml, colors)
    assert colors["text"][1:].encode("ascii") in restyled
    assert colors["background"][1:].encode("ascii") in restyled
    assert colors["primary"][1:].encode("ascii") in restyled
    assert colors["accent"][1:].encode("ascii") in restyled
    assert b"135000" not in restyled
    assert b"EDCA6C" not in restyled


def _sp(
    *,
    shape_id: str,
    name: str,
    x: int,
    y: int,
    cx: int,
    cy: int,
    sp_pr: str,
    tx_body: str = "",
) -> str:
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/>'
        f"</a:xfrm>{sp_pr}</p:spPr>{tx_body}</p:sp>"
    )


def test_restyle_writes_cover_display_face_and_solids_cheap_gradient() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="12",
            name="title",
            x="100",
            y="100",
            cx="4000000",
            cy="1200000",
            sp_pr='<a:prstGeom prst="rect"/><a:noFill/>',
            tx_body=(
                "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                '<a:rPr lang="zh-CN" sz="9600">'
                "<a:gradFill><a:gsLst>"
                '<a:gs pos="0"><a:schemeClr val="bg1"/></a:gs>'
                '<a:gs pos="100000"><a:srgbClr val="0F766E"/></a:gs>'
                "</a:gsLst></a:gradFill>"
                '<a:latin typeface="腾讯体"/><a:ea typeface="腾讯体"/>'
                "</a:rPr><a:t>立项汇报</a:t></a:r></a:p></p:txBody>"
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors, narrative_role="cover")
    assert DISPLAY_FACE_COVER.encode("utf-8") in restyled
    assert "腾讯体".encode("utf-8") not in restyled
    assert b"gradFill" not in restyled
    assert b'val="FFFFFF"' in restyled


def test_restyle_flips_dark_text_on_overlapping_dark_fill() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="9",
            name="pill",
            x="0",
            y="0",
            cx="2000000",
            cy="400000",
            sp_pr='<a:prstGeom prst="roundRect"/><a:solidFill><a:srgbClr val="135000"/></a:solidFill>',
        )
        + _sp(
            shape_id="8",
            name="label",
            x="10000",
            y="10000",
            cx="1800000",
            cy="300000",
            sp_pr='<a:prstGeom prst="rect"/><a:noFill/>',
            tx_body=(
                "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                '<a:rPr lang="zh-CN" sz="1400"><a:solidFill><a:srgbClr val="135000"/></a:solidFill>'
                "</a:rPr><a:t>数据底座</a:t></a:r></a:p></p:txBody>"
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert colors["primary"][1:].encode("ascii") in restyled
    assert b'val="FFFFFF"' in restyled


def test_restyle_does_not_treat_accent_stroke_as_dark_fill() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="8",
            name="bar",
            x="0",
            y="0",
            cx="6000000",
            cy="500000",
            sp_pr=(
                '<a:prstGeom prst="rect"/>'
                '<a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
                '<a:ln w="22225"><a:solidFill><a:schemeClr val="accent1"/></a:solidFill></a:ln>'
            ),
            tx_body=(
                "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                '<a:rPr lang="zh-CN" sz="1400"><a:solidFill><a:srgbClr val="135000"/></a:solidFill>'
                "</a:rPr><a:t>现状诊断</a:t></a:r></a:p></p:txBody>"
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors)
    assert colors["primary"][1:].encode("ascii") in restyled
    assert b'val="FFFFFF"' not in restyled


def test_restyle_raises_watermark_above_picture_and_paints_rings() -> None:
    lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#0F766E"},
    )
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="20",
            name="watermark",
            x="100",
            y="100",
            cx="2000000",
            cy="2000000",
            sp_pr='<a:prstGeom prst="rect"/><a:noFill/>',
            tx_body=(
                "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                '<a:rPr lang="zh-CN" sz="15300"><a:solidFill><a:schemeClr val="accent2"/></a:solidFill>'
                "</a:rPr><a:t>问</a:t></a:r></a:p></p:txBody>"
            ),
        )
        + _pic(pic_id="5", embed="rId8", cx="2360612", cy="6537326")
        + _sp(
            shape_id="30",
            name="ring",
            x="9000000",
            y="700000",
            cx="700000",
            cy="700000",
            sp_pr=(
                '<a:prstGeom prst="ellipse"/><a:noFill/>'
                '<a:ln w="9525"><a:solidFill><a:schemeClr val="accent2"/></a:solidFill></a:ln>'
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors, narrative_role="contents")
    text = restyled.decode("utf-8")
    assert text.rfind(">问<") > text.rfind("<p:pic>")
    assert 'prst="ellipse"' in text
    assert text.split('prst="ellipse"', 1)[1].count('val="accent1"') >= 1
    assert DISPLAY_FACE_COVER.encode("utf-8") in restyled


def test_restyle_uses_title_display_face_on_section_lockup() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="4",
            name="section",
            x="100",
            y="100",
            cx="4000000",
            cy="800000",
            sp_pr='<a:prstGeom prst="rect"/><a:noFill/>',
            tx_body=(
                "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                '<a:rPr lang="zh-CN" sz="3600"><a:latin typeface="微软雅黑"/>'
                '<a:ea typeface="微软雅黑"/></a:rPr><a:t>月结瓶颈</a:t></a:r></a:p></p:txBody>'
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors, narrative_role="section")
    assert DISPLAY_FACE_TITLE.encode("utf-8") in restyled
    assert "微软雅黑".encode("utf-8") not in restyled


def test_restyle_keeps_template_display_face() -> None:
    lock = compile_theme_lock("executive-light")
    colors = resolve_locked_theme_colors(lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="4",
            name="section",
            x="100",
            y="100",
            cx="4000000",
            cy="800000",
            sp_pr='<a:prstGeom prst="rect"/><a:noFill/>',
            tx_body=(
                "<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r>"
                '<a:rPr lang="zh-CN" sz="3600"><a:latin typeface="演示夏行楷"/>'
                '<a:ea typeface="演示夏行楷"/></a:rPr><a:t>月结瓶颈</a:t></a:r></a:p></p:txBody>'
            ),
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    restyled = apply_theme_restyle(xml, colors, narrative_role="section")
    assert "演示夏行楷".encode("utf-8") in restyled
    assert DISPLAY_FACE_TITLE.encode("utf-8") not in restyled


def test_restyle_hex_follows_contract_tokens_not_a_frozen_skin() -> None:
    teal_lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#0A7A6A", "accent": "#D85A12"},
        energy_class="brand-fill",
    )
    navy_lock = compile_theme_lock(
        "executive-light",
        brand={"primary": "#1F4FA9", "accent": "#334155"},
        energy_class="restrained",
    )
    teal = resolve_locked_theme_colors(teal_lock)
    navy = resolve_locked_theme_colors(navy_lock)
    light = "#A8D4FF"
    assert restyle_hex(light, teal, energy_class="brand-fill") == teal["accent"]
    restrained = restyle_hex(light, navy, energy_class="restrained")
    assert restrained == mix_color(navy["accent"], navy["surface"], 0.38)
    assert restrained != navy["background"]
    assert restyle_hex("#135000", teal, energy_class="brand-fill") == teal["primary"]
    assert restyle_hex("#135000", navy, energy_class="restrained") == navy["primary"]


def test_brand_fill_paints_large_unlabeled_paper_and_restrained_does_not() -> None:
    brand = {"primary": "#0A7A6A", "accent": "#D85A12"}
    fill_lock = compile_theme_lock(
        "executive-light", brand=brand, energy_class="brand-fill",
    )
    quiet_lock = compile_theme_lock(
        "executive-light", brand=brand, energy_class="restrained",
    )
    fill_colors = resolve_locked_theme_colors(fill_lock)
    quiet_colors = resolve_locked_theme_colors(quiet_lock)
    xml = (
        f'<p:sld xmlns:p="{PML}" xmlns:a="{DML}">'
        "<p:cSld><p:spTree>"
        + _sp(
            shape_id="9",
            name="panel",
            x="400000",
            y="400000",
            cx="8000000",
            cy="5000000",
            sp_pr='<a:prstGeom prst="rect"/><a:solidFill><a:srgbClr val="F7F8FA"/></a:solidFill>',
        )
        + "</p:spTree></p:cSld></p:sld>"
    ).encode("utf-8")
    filled = apply_theme_restyle(
        xml, fill_colors, narrative_role="cover", energy_class="brand-fill",
    )
    quiet = apply_theme_restyle(
        xml, quiet_colors, narrative_role="cover", energy_class="restrained",
    )
    assert fill_colors["primary"][1:].encode("ascii") in filled
    assert b'val="F7F8FA"' not in filled
    assert quiet_colors["primary"][1:].encode("ascii") not in quiet
