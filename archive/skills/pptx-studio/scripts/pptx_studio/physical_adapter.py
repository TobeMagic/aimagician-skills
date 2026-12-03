"""Bridge governed PPTX Studio plans to the portable physical OPC assembler.

The public catalog deliberately contains no commercial-template paths.  This
adapter is the only boundary allowed to resolve a selected package hash to a
private source file, turn approved region bindings into native shape slots,
and invoke the existing cross-package importer.  It never searches a client
folder for templates and it never accepts model-authored geometry or OOXML.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Mapping, Sequence

from window_pptx.page_template_library import (
    PageTemplate,
    SlotRecord,
    _compile_governed_content_inventory,
    _discover_slots,
)
from window_pptx.physical_assembly import (
    AssemblyImportContext,
    AssemblyPlan,
    AssemblyTargetSlide,
    AssetBindingSpec,
    AuthorityLock,
    ComponentImportSpec,
    HostCleanupSpec,
    PhysicalAssemblyReport,
    TextBindingSpec,
    _component_nodes_sha256,
    _component_nodes_bbox,
    _component_relationship_ids,
    _component_root_nodes,
    assemble_physical_deck,
)
from window_pptx.theme_restyle import ThemeRestyleError, compile_theme_lock

from .adaptation import adaptation_request_sha256, compile_adaptation, serialize_adaptation_plan
from .composition import composition_plan_sha256
from .composition import verify_composition_replay_lock
from .component_profiles import ComponentProfileError, ComponentProfileIndex
from .query import materialization_eligible
from .qa import run_studio_qa
from .role_policy import minimum_distinct_client_facts
from .surface_semantics import (
    STRUCTURAL_ORDINAL_RE,
    TEMPLATE_BRAND_RE as _TEMPLATE_BRAND_RE,
    compact_text,
    classify_text_surface,
    is_sequence_date_source,
)
from .structured_data import (
    StructuredDataError,
    contract_by_id,
    contract_for_source,
    expand_contract_text_values,
    expand_contract_values,
)


class PhysicalAdapterError(ValueError):
    """A selected catalog page cannot safely be materialized."""


# These are certified-template artefacts, never customer facts.  Leaving one
# behind is both a release failure and an unreasonable burden on an agent
# which only receives semantic regions rather than raw OOXML.  A longer,
# unbound narrative sentence is treated the same way: it is commercial sample
# copy, not a structural label such as "目录" or an axis tick.
_TEMPLATE_PLACEHOLDER_RE = re.compile(
    r"(?:20XX|20\dX|XXX|LOGO|(?:输入|添加|点击)[^\n]{0,12}标题|请替换|占位|某某|Lorem|Your\s+(?:title|text))",
    re.IGNORECASE,
)
_CERTIFIED_WORK_REPORT_SHA = "59b104d31bf3f44c15d407adefe51425c9dcd8bb5c5d1e2212fb38753dc72839"
_CARDINALITY_ADAPTATION_RELATIVE = Path(
    "intelligence/pptx-studio/annotations/timeline-cardinality-adaptations.v1.json"
)


def _client_binding_role(slot: SlotRecord, *, declared_role: str | None = None) -> str:
    """Classify a native text slot for content planning without exposing text.

    The historical importer role is intentionally conservative for OOXML
    assembly.  A client-facing outline needs a more useful distinction: a
    template's ``添加标题`` label, a percentage or money value, and a real
    report title should not all be presented as generic body slots.
    """

    return classify_text_surface(
        text=slot.text,
        semantic_role=slot.semantic_role,
        bbox=slot.bbox,
        declared_role=declared_role,
    )


def _automatic_sequence_component_groups(
    slots: Sequence[SlotRecord],
    *,
    declared_role: str | None,
    shape_to_component: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Publish ordered date/action pairs for a native timeline or roadmap.

    The inference uses source-private placeholder semantics and geometry, but
    returns only opaque group names and component fields.  A model therefore
    knows that one approved date belongs with one approved action without
    receiving coordinates, source text or shape identifiers.
    """

    if declared_role not in {"timeline", "roadmap", "process"}:
        return []
    if declared_role == "process":
        labels = [
            slot for slot in slots
            if slot.slot_id in shape_to_component
            and _client_binding_role(slot, declared_role=declared_role) == "label"
        ]
        bodies = [
            slot for slot in slots
            if slot.slot_id in shape_to_component
            and _client_binding_role(slot, declared_role=declared_role) == "body"
        ]
        if len(labels) < 2 or len(labels) != len(bodies):
            return []
        remaining = list(bodies)
        groups: list[dict[str, Any]] = []
        for index, label in enumerate(
            sorted(labels, key=lambda item: item.reading_order),
            start=1,
        ):
            label_x = int(label.bbox.get("x", 0)) + int(label.bbox.get("w", 0)) // 2
            label_y = int(label.bbox.get("y", 0)) + int(label.bbox.get("h", 0)) // 2
            body = min(
                remaining,
                key=lambda item: (
                    abs(int(item.bbox.get("x", 0)) + int(item.bbox.get("w", 0)) // 2 - label_x)
                    + abs(int(item.bbox.get("y", 0)) + int(item.bbox.get("h", 0)) // 2 - label_y),
                    item.reading_order,
                ),
            )
            remaining.remove(body)
            groups.append({
                "component_group": f"process-step.{index:02d}",
                "component_keys": [
                    shape_to_component[label.slot_id],
                    shape_to_component[body.slot_id],
                ],
                "component_intent": "process-step",
                "component_fields": ["label", "body"],
                "required": True,
            })
        return groups
    dates = [
        slot for slot in slots
        if slot.slot_id in shape_to_component
        and is_sequence_date_source(slot.text)
    ]
    actions = [
        slot for slot in slots
        if slot.slot_id in shape_to_component
        and slot not in dates
        and _client_binding_role(slot, declared_role=declared_role) in {"label", "body"}
    ]
    if len(dates) < 2 or len(actions) < len(dates):
        return []

    remaining = list(actions)
    groups: list[dict[str, Any]] = []
    for index, date in enumerate(
        sorted(dates, key=lambda item: (int(item.bbox.get("x", 0)), item.reading_order)),
        start=1,
    ):
        date_center = int(date.bbox.get("x", 0)) + int(date.bbox.get("w", 0)) // 2
        below = [
            item for item in remaining
            if int(item.bbox.get("y", 0)) >= int(date.bbox.get("y", 0))
        ]
        candidates = below or remaining
        if not candidates:
            return []
        action = min(
            candidates,
            key=lambda item: (
                abs(
                    int(item.bbox.get("x", 0))
                    + int(item.bbox.get("w", 0)) // 2
                    - date_center
                ),
                abs(int(item.bbox.get("y", 0)) - int(date.bbox.get("y", 0))),
                item.reading_order,
            ),
        )
        remaining.remove(action)
        groups.append({
            "component_group": f"timeline-step.{index:02d}",
            "component_keys": [
                shape_to_component[date.slot_id],
                shape_to_component[action.slot_id],
            ],
            "component_intent": "timeline-milestone",
            "component_fields": ["date", "action"],
            "required": True,
        })
    return groups


def _fragment_title_regions(
    slots: Sequence[SlotRecord], *, package_sha256: str, slide_number: int,
) -> list[dict[str, Any]]:
    """Publish certified one-character title lockups as a semantic surface.

    Editorial Chinese covers commonly build a title from deliberately placed
    single-character text boxes.  Treating those boxes as independent labels
    loses the art direction; treating them as arbitrary geometry would give an
    agent unsafe authoring authority.  This helper instead recognizes only
    source-certified ``title_fragment`` boxes, groups nearby horizontal title
    bands, and exposes one opaque semantic region per band.  The group ID is
    deterministic from the selected source, never from a client value.
    """

    # Decorative plus signs, slashes and similar glyphs are often classified
    # as title fragments by the conservative OOXML scanner.  They are part of
    # a locked composition, not writable characters in a client title.
    fragments = [
        slot for slot in slots
        if slot.semantic_role == "title_fragment" and slot.text.strip().isalnum()
    ]
    if len(fragments) < 2:
        return []
    heights = sorted(max(1, int(slot.bbox.get("h", 1))) for slot in fragments)
    median_height = heights[len(heights) // 2]
    # Separate distinct display lines while retaining intentionally staggered
    # characters within one large-title band.  The minimum prevents tiny
    # labels from accidentally forming a title group.
    vertical_gap = max(160, median_height // 2)
    bands: list[list[SlotRecord]] = []
    for slot in sorted(fragments, key=lambda item: (int(item.bbox.get("y", 0)), int(item.bbox.get("x", 0)), item.slot_id)):
        if not bands:
            bands.append([slot])
            continue
        previous_y = max(int(item.bbox.get("y", 0)) for item in bands[-1])
        if int(slot.bbox.get("y", 0)) - previous_y > vertical_gap:
            bands.append([slot])
        else:
            bands[-1].append(slot)

    regions: list[dict[str, Any]] = []
    # A display band can contain several independent editorial lockups.  For
    # example, three two-character ideas may share the top row of a page.
    # Joining the entire row turns three components into a fictitious six
    # character title surface and lets a planner corrupt all three concepts
    # with one heading.  Split on a genuine horizontal whitespace gap while
    # preserving intentionally overlapping/staggered characters in one word.
    horizontal_gap_floor = max(160, median_height // 4)
    ordinal = 0
    for band in bands:
        ordered_band = sorted(
            band,
            key=lambda item: (
                int(item.bbox.get("x", 0)), int(item.bbox.get("y", 0)),
                item.reading_order, item.slot_id,
            ),
        )
        clusters: list[list[SlotRecord]] = []
        previous_right: int | None = None
        for slot in ordered_band:
            left = int(slot.bbox.get("x", 0))
            right = left + max(1, int(slot.bbox.get("w", 1)))
            if (
                not clusters
                or previous_right is None
                or left - previous_right > horizontal_gap_floor
            ):
                clusters.append([slot])
            else:
                clusters[-1].append(slot)
            previous_right = max(right, previous_right or right)
        for cluster in clusters:
            if len(cluster) < 2:
                continue
            ordinal += 1
            regions.append({
                "region_id": f"fragment_title_{package_sha256[:24]}_{slide_number:03d}_{ordinal}",
                "native_capacity": len(cluster),
                "slots": tuple(cluster),
            })
    return regions

def _unbound_template_clear_reason(
    value: str, *, occurrence_count: int = 1, declared_role: str | None = None,
) -> str | None:
    """Classify only safe, non-client source copy for compiler-owned clearing."""

    compact = compact_text(value)
    if not compact:
        return None
    if _TEMPLATE_PLACEHOLDER_RE.search(compact):
        return "template-placeholder"
    if _TEMPLATE_BRAND_RE.search(compact):
        return "template-brand-residue"
    if occurrence_count >= 3 and re.fullmatch(r"\d+(?:\.\d+)?(?:万|元|%|人|项|个)?", compact):
        return "template-repeated-data"
    if declared_role == "contents" and STRUCTURAL_ORDINAL_RE.fullmatch(compact):
        return None
    if re.fullmatch(r"\d{1,2}", compact):
        return "template-ordinal"
    # Only certified watermark glyphs stay. A leftover 工/作/思 letter from a
    # fragmented source title is sample copy, not chrome.
    if compact in {"问", "答"}:
        return "decorative-watermark-retain"
    # Source copy is retained only where it is a truly generic navigation
    # token.  Everything else requires an explicit client-fact binding: this
    # prevents short but semantically wrong template slogans (for example a
    # generic two-layer concept) from escaping the old length-only rule.
    if compact.casefold() not in {"目录", "contents", "part", "ppt"}:
        return "unbound-template-copy"
    return None


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_json(value: Mapping[str, Any]) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _write_json(path: Path, value: Mapping[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical_json(value)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return _sha256_bytes(raw)


def _safe_private_root(value: Path | str) -> Path:
    root = Path(value).expanduser().resolve(strict=False)
    if root.is_symlink() or not root.is_dir():
        raise PhysicalAdapterError("PRIVATE_SOURCE_ROOT_INVALID")
    return root


def resolve_catalog_sources(
    catalog: Mapping[str, Any], *, private_source_root: Path | str,
    required_package_hashes: set[str] | None = None,
) -> dict[str, Path]:
    """Resolve required immutable package hashes below one private root.

    The traversal is deliberately limited to the catalog's active categories.
    This makes template discovery impossible in a clean client requirement
    directory and makes duplicate package hashes fail instead of being chosen
    opportunistically.
    """

    root = _safe_private_root(private_source_root)
    active = catalog.get("active_categories")
    pages = catalog.get("pages")
    if not isinstance(active, list) or not active or not isinstance(pages, list):
        raise PhysicalAdapterError("CATALOG_SCHEMA_INVALID")
    catalog_hashes = {
        str(page.get("package_sha256"))
        for page in pages
        if isinstance(page, Mapping)
        and isinstance(page.get("package_sha256"), str)
        and len(str(page["package_sha256"])) == 64
    }
    if not catalog_hashes:
        raise PhysicalAdapterError("CATALOG_PACKAGES_EMPTY")
    if required_package_hashes is None:
        wanted = catalog_hashes
    elif (
        not required_package_hashes
        or any(not isinstance(item, str) or len(item) != 64 for item in required_package_hashes)
        or not required_package_hashes.issubset(catalog_hashes)
    ):
        raise PhysicalAdapterError("CATALOG_REQUIRED_PACKAGES_INVALID")
    else:
        wanted = required_package_hashes
    found: dict[str, Path] = {}
    for category in active:
        if not isinstance(category, str) or not category:
            raise PhysicalAdapterError("CATALOG_CATEGORY_INVALID")
        directory = root / category
        if directory.is_symlink() or not directory.is_dir():
            raise PhysicalAdapterError("PRIVATE_CATEGORY_MISSING")
        for package in sorted(directory.rglob("*.pptx"), key=lambda item: item.as_posix()):
            if package.is_symlink() or not package.is_file():
                raise PhysicalAdapterError("PRIVATE_SOURCE_PATH_INVALID")
            digest = _sha256_file(package)
            if digest not in wanted:
                continue
            previous = found.get(digest)
            if previous is not None and previous != package:
                raise PhysicalAdapterError("PRIVATE_PACKAGE_HASH_AMBIGUOUS")
            found[digest] = package.resolve(strict=True)
    missing = sorted(wanted - set(found))
    if missing:
        raise PhysicalAdapterError("PRIVATE_PACKAGE_MISSING")
    return found


def _selected_package_hashes(composition_plan: Mapping[str, Any]) -> set[str]:
    """Return the only private packages a locked composition may read.

    A compiled plan already pins each selected source page to one immutable
    package SHA.  Scanning every catalog package during preflight/assembly is
    needless I/O, slows a normal client run on network-mounted libraries and
    expands the private-byte surface beyond the authorised deck.  This helper
    makes the plan's source closure the sole read scope.
    """

    slides = composition_plan.get("slides")
    if not isinstance(slides, list) or not slides:
        raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
    hashes: set[str] = set()
    for selected in slides:
        source = selected.get("source") if isinstance(selected, Mapping) else None
        package_sha = source.get("package_sha256") if isinstance(source, Mapping) else None
        if not isinstance(package_sha, str) or re.fullmatch(r"[0-9a-f]{64}", package_sha) is None:
            raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
        hashes.add(package_sha)
    return hashes


def _component_source_hashes(
    composition_plan: Mapping[str, Any], *, component_profiles: ComponentProfileIndex | None,
) -> set[str]:
    """Return the exact private package closure for selected components."""

    hashes = _selected_package_hashes(composition_plan)
    for selected in composition_plan.get("slides", []):
        source = selected.get("source") if isinstance(selected, Mapping) else None
        assembly = source.get("component_assembly") if isinstance(source, Mapping) else None
        if assembly is None:
            continue
        if component_profiles is None or not isinstance(assembly, Mapping):
            raise PhysicalAdapterError("COMPONENT_PROFILE_REQUIRED")
        try:
            placements = _component_placements(source, component_profiles=component_profiles)
        except ComponentProfileError as exc:
            raise PhysicalAdapterError(str(exc)) from exc
        hashes.update(component.package_sha256 for _anchor, component in placements)
        hashes.update(
            anchor.canvas_source_package_sha256
            for anchor, _component in placements
            if anchor.anchor_mode == "canvas"
            and isinstance(anchor.canvas_source_package_sha256, str)
        )
    return hashes


def _component_placements(
    source: Mapping[str, Any], *, component_profiles: ComponentProfileIndex,
) -> tuple[tuple[Any, Any], ...]:
    """Resolve a plan's private V3/V4 component authority to one-to-one pairs.

    V4 is deliberately placement based: each imported component removes one
    distinct certified host reservation.  V3 remains readable for replay but
    is a single-placement-only legacy route.
    """

    assembly = source.get("component_assembly")
    host_page_id = source.get("page_id")
    if not isinstance(assembly, Mapping) or not isinstance(host_page_id, str):
        raise PhysicalAdapterError("COMPONENT_PLAN_INVALID")
    raw_placements = assembly.get("placements")
    if raw_placements is not None:
        if (
            not isinstance(raw_placements, list)
            or any(
                not isinstance(entry, Mapping)
                or set(entry) != {"host_anchor_id", "component_id", "component_intent"}
                or not isinstance(entry.get("host_anchor_id"), str)
                or not isinstance(entry.get("component_id"), str)
                or not isinstance(entry.get("component_intent"), str)
                for entry in raw_placements
            )
        ):
            raise PhysicalAdapterError("COMPONENT_PLAN_INVALID")
        return component_profiles.validate_placements(
            host_page_id=host_page_id,
            placements=tuple(
                (str(entry["host_anchor_id"]), str(entry["component_id"]))
                for entry in raw_placements
            ),
        )
    anchor_id = assembly.get("host_anchor_id")
    component_ids = assembly.get("component_ids")
    if (
        not isinstance(anchor_id, str)
        or not isinstance(component_ids, list)
        or len(component_ids) != 1
        or any(not isinstance(value, str) for value in component_ids)
    ):
        raise PhysicalAdapterError("COMPONENT_PLAN_INVALID")
    anchor, components = component_profiles.validate_selection(
        host_page_id=host_page_id, host_anchor_id=anchor_id,
        component_ids=(str(component_ids[0]),),
    )
    return ((anchor, components[0]),)


def _host_cleanup_specs(
    placements: Sequence[tuple[Any, Any]],
) -> tuple[HostCleanupSpec, ...]:
    """Deduplicate profile-certified unused host variants for one target page."""

    by_shape_set: dict[tuple[int, ...], HostCleanupSpec] = {}
    claimed: set[int] = set()
    for anchor, _component in placements:
        shape_ids = tuple(anchor.removable_shape_ids)
        if not shape_ids:
            continue
        digest = anchor.removable_shape_sha256
        if not isinstance(digest, str):
            raise PhysicalAdapterError("COMPONENT_PROFILE_HOST_CLEANUP_INVALID")
        if claimed.intersection(shape_ids):
            existing = by_shape_set.get(shape_ids)
            if existing is None or existing.shape_sha256 != digest:
                raise PhysicalAdapterError("COMPONENT_PROFILE_HOST_CLEANUP_OVERLAP")
            continue
        claimed.update(shape_ids)
        by_shape_set[shape_ids] = HostCleanupSpec(
            shape_ids=shape_ids, shape_sha256=digest,
        )
    return tuple(
        by_shape_set[key] for key in sorted(by_shape_set)
    )


def _load_timeline_cardinality_adaptations(
    private_source_root: Path | str,
) -> dict[tuple[str, str, int], HostCleanupSpec]:
    """Load the small curator-only sequence adaptation registry fail-closed."""

    path = _private_root_for_source_root(private_source_root) / _CARDINALITY_ADAPTATION_RELATIVE
    if not path.is_file():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PhysicalAdapterError("TIMELINE_CARDINALITY_ADAPTATION_INVALID") from exc
    entries = payload.get("adaptations") if isinstance(payload, Mapping) else None
    if (
        payload.get("schema_version") != "pptx-studio-timeline-cardinality-adaptations.v1"
        or not isinstance(entries, list)
    ):
        raise PhysicalAdapterError("TIMELINE_CARDINALITY_ADAPTATION_INVALID")
    resolved: dict[tuple[str, str, int], HostCleanupSpec] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise PhysicalAdapterError("TIMELINE_CARDINALITY_ADAPTATION_INVALID")
        page_id, role, minimum_capacity = (
            entry.get("page_id"), entry.get("role"), entry.get("minimum_capacity"),
        )
        shape_ids, digest = entry.get("shape_ids"), entry.get("shape_sha256")
        if (
            not isinstance(page_id, str)
            or not page_id
            or role not in {"timeline", "roadmap"}
            or type(minimum_capacity) is not int
            or minimum_capacity < 2
            or not isinstance(shape_ids, list)
            or not shape_ids
            or len(set(shape_ids)) != len(shape_ids)
            or any(type(shape_id) is not int or shape_id < 1 for shape_id in shape_ids)
            or not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
        ):
            raise PhysicalAdapterError("TIMELINE_CARDINALITY_ADAPTATION_INVALID")
        key = (page_id, role, minimum_capacity)
        if key in resolved:
            raise PhysicalAdapterError("TIMELINE_CARDINALITY_ADAPTATION_AMBIGUOUS")
        resolved[key] = HostCleanupSpec(
            shape_ids=tuple(shape_ids), shape_sha256=digest,
        )
    return resolved


def certified_timeline_cardinality_adaptation_keys(
    *, private_source_root: Path | str,
) -> frozenset[tuple[str, str, int]]:
    """Return opaque eligible page/role/capacity tuples for style planning.

    Shape closures and their hashes remain inside the physical adapter.  The
    planner receives only an already-certified opaque eligibility tuple and
    cannot turn it into a general deletion request.
    """

    return frozenset(_load_timeline_cardinality_adaptations(private_source_root))


def _timeline_cardinality_cleanup_specs(
    *, private_source_root: Path | str, page_id: str, role: str,
    minimum_capacity: object,
) -> tuple[HostCleanupSpec, ...]:
    """Resolve one private, hash-bound timeline-node removal contract."""

    if role not in {"timeline", "roadmap"} or type(minimum_capacity) is not int:
        return ()
    entry = _load_timeline_cardinality_adaptations(private_source_root).get(
        (page_id, role, minimum_capacity),
    )
    return (entry,) if entry is not None else ()


def _merge_cleanup_specs(*groups: Sequence[HostCleanupSpec]) -> tuple[HostCleanupSpec, ...]:
    """Reject overlapping cleanup closures before they reach the assembler."""

    merged: list[HostCleanupSpec] = []
    claimed: set[int] = set()
    for group in groups:
        for spec in group:
            if claimed.intersection(spec.shape_ids):
                raise PhysicalAdapterError("CERTIFIED_CLEANUP_OVERLAP")
            claimed.update(spec.shape_ids)
            merged.append(spec)
    return tuple(merged)


def _requested_minimum_capacity(selected: Mapping[str, Any]) -> int | None:
    """Recover the request's semantic capacity from sealed composition evidence."""

    evidence = selected.get("evidence")
    if not isinstance(evidence, Mapping):
        return None
    capacity, residue = evidence.get("capacity"), evidence.get("capacity_residue")
    if type(capacity) is not int or type(residue) is not int:
        return None
    minimum = capacity - residue
    return minimum if minimum >= 1 else None


def resolve_component_import_specs(
    source: Mapping[str, Any], *,
    component_profiles: ComponentProfileIndex | None,
    source_paths: Mapping[str, Path],
    context: AssemblyImportContext,
) -> tuple[ComponentImportSpec, ...]:
    """Map opaque V3/V4 selections to verified native closures, privately."""

    assembly = source.get("component_assembly")
    if assembly is None:
        return ()
    if component_profiles is None or not isinstance(assembly, Mapping):
        raise PhysicalAdapterError("COMPONENT_PROFILE_REQUIRED")
    host_package_sha = source.get("package_sha256")
    host_slide_number = source.get("slide_number")
    if (
        not isinstance(host_package_sha, str)
        or type(host_slide_number) is not int
    ):
        raise PhysicalAdapterError("COMPONENT_PLAN_INVALID")
    try:
        placements = _component_placements(source, component_profiles=component_profiles)
    except ComponentProfileError as exc:
        raise PhysicalAdapterError(str(exc)) from exc
    host_path = source_paths.get(host_package_sha)
    if host_path is None:
        raise PhysicalAdapterError("COMPONENT_HOST_SOURCE_MISSING")
    _context, host_graph = context.graph_for(host_path, host_package_sha, host_slide_number)
    resolved: list[ComponentImportSpec] = []
    for anchor, component in placements:
        if anchor.package_sha256 != host_package_sha or anchor.slide_number != host_slide_number:
            raise PhysicalAdapterError("COMPONENT_PROFILE_HOST_SOURCE_DRIFT")
        if host_graph.slide_sha != anchor.slide_sha256:
            raise PhysicalAdapterError("COMPONENT_PROFILE_HOST_SLIDE_DRIFT")
        if anchor.anchor_mode == "replacement":
            try:
                host_nodes = _component_root_nodes(
                    ET.fromstring(host_graph.slide_xml), shape_ids=anchor.shape_ids,
                    label="COMPONENT_HOST_ANCHOR",
                )
            except (ET.ParseError, ValueError) as exc:
                raise PhysicalAdapterError("COMPONENT_PROFILE_HOST_CLOSURE_INVALID") from exc
            if _component_nodes_sha256(host_nodes) != anchor.host_anchor_sha256:
                raise PhysicalAdapterError("COMPONENT_PROFILE_HOST_ANCHOR_DRIFT")
        elif anchor.anchor_mode == "canvas":
            if (
                not isinstance(anchor.canvas_source_package_sha256, str)
                or type(anchor.canvas_source_slide_number) is not int
                or not isinstance(anchor.canvas_source_slide_sha256, str)
                or not anchor.canvas_shape_ids
                or not isinstance(anchor.canvas_sha256, str)
                or anchor.canvas_bbox is None
            ):
                raise PhysicalAdapterError("COMPONENT_PROFILE_CANVAS_INVALID")
            canvas_path = source_paths.get(anchor.canvas_source_package_sha256)
            if canvas_path is None:
                raise PhysicalAdapterError("COMPONENT_CANVAS_SOURCE_MISSING")
            _context, canvas_graph = context.graph_for(
                canvas_path, anchor.canvas_source_package_sha256,
                anchor.canvas_source_slide_number,
            )
            if canvas_graph.slide_sha != anchor.canvas_source_slide_sha256:
                raise PhysicalAdapterError("COMPONENT_PROFILE_CANVAS_SOURCE_DRIFT")
            try:
                canvas_nodes = _component_root_nodes(
                    ET.fromstring(canvas_graph.slide_xml), shape_ids=anchor.canvas_shape_ids,
                    label="COMPONENT_CANVAS",
                )
            except (ET.ParseError, ValueError) as exc:
                raise PhysicalAdapterError("COMPONENT_PROFILE_CANVAS_CLOSURE_INVALID") from exc
            if _component_nodes_sha256(canvas_nodes) != anchor.canvas_sha256:
                raise PhysicalAdapterError("COMPONENT_PROFILE_CANVAS_DRIFT")
            canvas_bbox = _component_nodes_bbox(canvas_nodes)
            if canvas_bbox is None or (
                canvas_bbox[0], canvas_bbox[1],
                canvas_bbox[2] - canvas_bbox[0], canvas_bbox[3] - canvas_bbox[1],
            ) != anchor.canvas_bbox:
                raise PhysicalAdapterError("COMPONENT_PROFILE_CANVAS_BOUNDS_DRIFT")
        else:
            raise PhysicalAdapterError("COMPONENT_PROFILE_ANCHOR_MODE_INVALID")
        component_path = source_paths.get(component.package_sha256)
        if component_path is None:
            raise PhysicalAdapterError("COMPONENT_SOURCE_MISSING")
        _context, component_graph = context.graph_for(
            component_path, component.package_sha256, component.slide_number,
        )
        if component_graph.slide_sha != component.slide_sha256:
            raise PhysicalAdapterError("COMPONENT_PROFILE_SOURCE_SLIDE_DRIFT")
        try:
            nodes = _component_root_nodes(
                ET.fromstring(component_graph.slide_xml), shape_ids=component.shape_ids,
                label="COMPONENT_SOURCE",
            )
        except (ET.ParseError, ValueError) as exc:
            raise PhysicalAdapterError("COMPONENT_PROFILE_SOURCE_CLOSURE_INVALID") from exc
        if _component_nodes_sha256(nodes) != component.component_sha256:
            raise PhysicalAdapterError("COMPONENT_PROFILE_COMPONENT_DRIFT")
        relationship_ids = _component_relationship_ids(nodes)
        if relationship_ids != component.relationship_ids:
            raise PhysicalAdapterError("COMPONENT_PROFILE_RELATIONSHIP_DRIFT")
        source_slots = {
            slot.slot_id: slot for slot in _discover_slots(
                component_graph.slide_xml.decode("utf-8", errors="replace"),
            )
        }
        for field in component.fields:
            slot = source_slots.get(f"shape_{field.shape_id}")
            if slot is None or slot.max_chars < field.max_chars:
                raise PhysicalAdapterError("COMPONENT_PROFILE_FIELD_DRIFT")
        component_bbox = _component_nodes_bbox(nodes)
        if component_bbox is None:
            raise PhysicalAdapterError("COMPONENT_PROFILE_COMPONENT_GEOMETRY_UNAVAILABLE")
        if anchor.anchor_mode == "canvas" and (
            component_bbox[2] - component_bbox[0], component_bbox[3] - component_bbox[1]
        ) != (anchor.canvas_bbox[2], anchor.canvas_bbox[3]):
            raise PhysicalAdapterError("COMPONENT_PROFILE_CANVAS_BOUNDS_MISMATCH")
        resolved.append(ComponentImportSpec(
            source_path=str(component_path), source_package_sha256=component.package_sha256,
            source_slide_number=component.slide_number,
            source_slide_sha256=component.slide_sha256,
            source_shape_ids=component.shape_ids,
            host_anchor_shape_ids=anchor.shape_ids,
            component_sha256=component.component_sha256,
            host_anchor_sha256=anchor.host_anchor_sha256,
            relationship_ids=relationship_ids,
            canvas_bbox=anchor.canvas_bbox if anchor.anchor_mode == "canvas" else None,
            canvas_anchor_sha256=anchor.canvas_sha256 if anchor.anchor_mode == "canvas" else None,
        ))
    return tuple(resolved)


def _slot_graph(slots: Sequence[SlotRecord]) -> dict[str, Any]:
    records = []
    for item in slots:
        records.append({
            "slot_id": item.slot_id,
            "shape_id": item.shape_id,
            "kind": item.kind,
            "semantic_role": item.semantic_role,
            "region": item.region,
            "reading_order": item.reading_order,
            "bbox": dict(item.bbox),
            "max_chars": item.max_chars,
            "source_text": item.text,
            "source_text_sha256": _sha256_bytes(item.text.encode("utf-8")),
            "source_char_count": item.source_char_count,
            "source_line_count": item.source_line_count,
            "source_run_count": item.source_run_count,
            "group_id": item.group_id,
            "group_order": item.group_order,
            "font_size_pt": item.font_size_pt,
            "allowed_binding_modes": list(item.allowed_binding_modes),
        })
    return {
        "text_slot_ids": [item.slot_id for item in slots],
        "text_slot_count": len(slots),
        "reading_order": [item.slot_id for item in slots],
        "fragment_groups": [],
        "slots": records,
    }


def _fact_id(prefix: str, value: str) -> str:
    return f"{prefix}-{_sha256_bytes(value.encode('utf-8'))[:24]}"


def _source_fact(value: str) -> tuple[str, dict[str, Any]]:
    identifier = _fact_id("source", value)
    return identifier, {
        "id": identifier,
        "kind": "label",
        "text": value,
        "allowed_renderings": [value],
        "language": "und",
        "source_id": "template-source",
        "locator": "private-template",
        "required": False,
    }


def _certified_metric_font_scales(
    *, package_sha256: str, slide_number: int, bindings: Mapping[str, str],
) -> dict[str, int]:
    """Return private visual safeguards for certified paired metric/unit slots.

    The page itself declares the only allowable source and field.  This lets a
    decimal value retain a readable emphasis beside its fixed-position unit
    without exposing geometry or allowing agent-authored typography.
    """

    if package_sha256 != _CERTIFIED_WORK_REPORT_SHA or slide_number != 8:
        return {}
    # The narrow external-card value frame is intentionally much smaller than
    # its peer cards; 40% keeps a decimal numeral on one baseline while the
    # adjacent native "亿元" keeps the template's intended unit hierarchy.
    return {"shape_40": 40_000} if bindings.get("shape_40") else {}


def _certified_fragment_font_scales(
    *, package_sha256: str, slide_number: int, bindings: Mapping[str, str],
) -> dict[str, int]:
    """Apply a safe, source-specific font scale to fragile display glyphs.

    Some certified Chinese art-title fonts have oversized left-bearing outlines
    in LibreOffice/PowerPoint-compatible rendering. Keeping every other
    source property but applying the source-certified scale to every glyph in
    a lockup preserves its composition while avoiding accidental glyph
    collisions. This is an internal repair rule keyed only by the certified
    package/slide, never model authority.
    """

    if package_sha256 != _CERTIFIED_WORK_REPORT_SHA:
        return {}
    scales_by_slide = {
        # The cover's lower display line is assembled from six independently
        # positioned glyphs.  Its original Chinese font has an unusually wide
        # right bearing in portable renderers; a bounded certified scale keeps
        # a four-character client title inside the last native glyph frame.
        1: {
            "shape_6": 42_000, "shape_7": 42_000, "shape_8": 42_000,
            "shape_9": 42_000, "shape_10": 42_000,
            "shape_11": 48_000, "shape_12": 48_000, "shape_15": 48_000,
            "shape_16": 48_000, "shape_13": 48_000, "shape_14": 48_000,
        },
        # Section dividers use deliberately oversized individual glyphs.  A
        # bounded scale is necessary for portable renderers to retain the
        # intended negative space between the characters.
        3: {"shape_5": 72_000, "shape_7": 72_000, "shape_12": 72_000, "shape_13": 72_000},
        4: {"shape_5": 72_000, "shape_7": 72_000, "shape_12": 72_000, "shape_13": 72_000},
        10: {"shape_5": 72_000, "shape_7": 72_000, "shape_12": 72_000, "shape_13": 72_000},
        13: {"shape_5": 72_000, "shape_7": 72_000, "shape_12": 72_000},
        # Closing-page calligraphy uses four independently positioned glyphs;
        # portable renderers need a slightly tighter certified size so the
        # final glyph does not collide with its neighbour.
        15: {"shape_11": 48_000, "shape_12": 48_000, "shape_15": 48_000, "shape_16": 48_000},
    }
    return {
        slot_id: scale
        for slot_id, scale in scales_by_slide.get(slide_number, {}).items()
        if bindings.get(slot_id)
    }


def _request_facts(request: Mapping[str, Any]) -> dict[str, str]:
    raw = request.get("facts")
    if not isinstance(raw, list):
        raise PhysicalAdapterError("ADAPTATION_REQUEST_INVALID")
    result: dict[str, str] = {}
    for item in raw:
        if not isinstance(item, Mapping) or not isinstance(item.get("fact_id"), str) or not isinstance(item.get("value"), str):
            raise PhysicalAdapterError("ADAPTATION_REQUEST_INVALID")
        result[str(item["fact_id"])] = str(item["value"])
    return result


def _structured_data_requests(request: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Read validated per-slide datasets without exposing any private mapping."""

    raw = request.get("structured_data")
    if not isinstance(raw, list):
        raise PhysicalAdapterError("ADAPTATION_REQUEST_INVALID")
    result: dict[str, Mapping[str, Any]] = {}
    for entry in raw:
        if (
            not isinstance(entry, Mapping)
            or not isinstance(entry.get("slide_id"), str)
            or not isinstance(entry.get("contract_id"), str)
            or not isinstance(entry.get("values"), Mapping)
            or str(entry["slide_id"]) in result
        ):
            raise PhysicalAdapterError("ADAPTATION_REQUEST_INVALID")
        result[str(entry["slide_id"])] = entry
    return result


def _page_lookup(catalog: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]]]:
    pages = catalog.get("pages")
    regions = catalog.get("regions")
    if not isinstance(pages, list) or not isinstance(regions, list):
        raise PhysicalAdapterError("CATALOG_SCHEMA_INVALID")
    page_by_id = {
        str(item.get("page_id")): item for item in pages
        if isinstance(item, Mapping) and isinstance(item.get("page_id"), str)
    }
    region_by_id = {
        str(item.get("region_id")): item for item in regions
        if isinstance(item, Mapping) and isinstance(item.get("region_id"), str)
    }
    if not page_by_id:
        raise PhysicalAdapterError("CATALOG_PAGES_EMPTY")
    return page_by_id, region_by_id


def _deduplicate_nested_alias_slots(
    slots: Sequence[SlotRecord],
) -> tuple[tuple[SlotRecord, ...], frozenset[str]]:
    """Hide a duplicate writable surface inside one native composite.

    A few certified source pages contain two textual child shapes at precisely
    the same local position inside the *same outer group*.  They are visual
    aliases (usually an effect layer), not two client-copy fields.  Publishing
    both lets an author bind two different facts to coincident text boxes and
    creates an avoidable collision in the output.  The visually painted
    foreground is normally later in drawing order, so it wins over its
    same-position shadow/effect peer.

    This is deliberately much narrower than a geometry de-duplication rule:
    sibling cards in separate groups can legitimately share their local
    coordinates, so they are never collapsed.  We only suppress an exact
    role-and-bounds duplicate where both shapes share the same outer group.
    The final reading-order surface remains the sole editable component; the
    adapter clears the suppressed source copy as ordinary unbound template
    content during materialisation.
    """

    ordered = sorted(slots, key=lambda item: item.reading_order)
    winner_by_key: dict[tuple[str, str, int, int, int, int], SlotRecord] = {}
    aliases: set[str] = set()
    for slot in ordered:
        group_id = slot.group_id
        if not isinstance(group_id, str) or not (
            group_id.startswith("group_") or group_id.startswith("fragment_")
        ):
            continue
        # ``group_89_22`` and ``group_89_86`` are children of the same outer
        # composite; ``group_15`` and ``group_26`` are independent cards.
        # The same rule catches exact duplicate members of a synthesized
        # fragment lockup (``fragment_01``) without collapsing letters that
        # occupy different positions.
        outer_group = group_id.split("_", 2)[1]
        box = slot.bbox
        key = (
            outer_group,
            slot.semantic_role,
            int(box["x"]), int(box["y"]), int(box["w"]), int(box["h"]),
        )
        previous = winner_by_key.get(key)
        if previous is not None:
            aliases.add(previous.slot_id)
        winner_by_key[key] = slot
    retained = [
        slot for slot in ordered
        if (
            not isinstance(slot.group_id, str)
            or not (slot.group_id.startswith("group_") or slot.group_id.startswith("fragment_"))
            or winner_by_key.get((
                slot.group_id.split("_", 2)[1], slot.semantic_role,
                int(slot.bbox["x"]), int(slot.bbox["y"]), int(slot.bbox["w"]), int(slot.bbox["h"]),
            )) is slot
        )
    ]
    return tuple(retained), frozenset(aliases)


def _private_root_for_source_root(private_source_root: Path | str) -> Path:
    """Resolve the private library root without consulting a client folder."""

    source_root = Path(private_source_root).expanduser().resolve(strict=False)
    # Production passes ``<private>/sources/<provider>``.  The lower-level
    # adapter also supports a direct ``<private>`` root for isolated local
    # libraries and tests.  Neither form performs discovery outside the
    # explicit private root supplied by the caller.
    if source_root.parent.name == "sources":
        return source_root.parent.parent
    return source_root


def _curated_component_groups(
    *,
    private_source_root: Path | str,
    package_sha256: str,
    slide_number: int,
    shape_to_component: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Load optional private visual-component annotations for one source page.

    Native OOXML group membership is useful but incomplete: a designer can
    build a visual card from a heading, narrative and a separately-grouped
    metric.  The private annotation is therefore the cataloguer's explicit
    semantic assertion of that card.  It contains identifiers only; no
    commercial source text, geometry or bytes leave the private library.
    """

    path = (
        _private_root_for_source_root(private_source_root)
        / "intelligence" / "pptx-studio" / "annotations"
        / "component-groups.v1.json"
    )
    if not path.is_file():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID") from exc
    if payload.get("schema_version") != "1.0" or not isinstance(payload.get("pages"), list):
        raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID")
    matching = [
        entry for entry in payload["pages"]
        if isinstance(entry, Mapping)
        and entry.get("package_sha256") == package_sha256
        and entry.get("slide_number") == slide_number
    ]
    if len(matching) > 1:
        raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_AMBIGUOUS")
    if not matching:
        return []
    groups = matching[0].get("component_groups")
    if not isinstance(groups, list):
        raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID")
    result: list[dict[str, Any]] = []
    used_keys: set[str] = set()
    for entry in groups:
        if not isinstance(entry, Mapping):
            raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID")
        group_key, intent, shape_ids = (
            entry.get("component_group"), entry.get("component_intent"), entry.get("shape_ids"),
        )
        component_fields = entry.get("component_fields")
        required = entry.get("required", False)
        if (
            not isinstance(group_key, str) or not group_key
            or not isinstance(intent, str) or not intent
            or not isinstance(shape_ids, list) or len(shape_ids) < 2
            or not isinstance(required, bool)
            or (component_fields is not None and (
                not isinstance(component_fields, list)
                or len(component_fields) != len(shape_ids)
                or any(not isinstance(field, str) or not field for field in component_fields)
                or len(set(component_fields)) != len(component_fields)
            ))
        ):
            raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID")
        available_shape_ids = [
            shape_id for shape_id in shape_ids
            if isinstance(shape_id, str) and shape_id in shape_to_component
        ]
        # A V4 host can deliberately reserve a complete visual card for a
        # native imported component, or remove a complete unused card through
        # a hash-bound cleanup spec.  In both cases none of that host card's
        # text surfaces remain publishable.  Keeping its old page-level group
        # would require facts for invisible shapes; treating it as source
        # drift would make safe component assembly impossible.  A *partial*
        # disappearance is still a hard failure because it would leave a
        # broken visual card or an unverified source mutation.
        if not available_shape_ids:
            continue
        if len(available_shape_ids) != len(shape_ids):
            raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_SOURCE_DRIFT")
        component_keys: list[str] = []
        for shape_id in shape_ids:
            if not isinstance(shape_id, str) or shape_id not in shape_to_component:
                raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_SOURCE_DRIFT")
            component_key = shape_to_component[shape_id]
            if component_key in component_keys:
                raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID")
            component_keys.append(component_key)
        overlap = used_keys.intersection(component_keys)
        if overlap:
            raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_OVERLAP")
        used_keys.update(component_keys)
        result.append({
            "component_group": group_key,
            "component_keys": component_keys,
            "component_intent": intent,
            "required": required,
            **({"component_fields": list(component_fields)} if component_fields is not None else {}),
        })
    if len({item["component_group"] for item in result}) != len(result):
        raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_INVALID")
    return result


def preflight_native_slots(
    composition_plan: Mapping[str, Any],
    *,
    catalog: Mapping[str, Any],
    private_source_root: Path | str,
    component_profiles: ComponentProfileIndex | None = None,
) -> dict[str, Any]:
    """Return value-free, source-authoritative capacity for selected regions.

    Catalog capacity is suitable for retrieval, but the OOXML shape that will
    actually be adapted is the final authority.  This deliberately runs after
    composition and before a client value is placed in an adaptation request.
    It exposes only stable plan identifiers, package hashes and numeric slot
    capacities: neither private paths nor source/client text can escape.
    """

    if composition_plan.get("schema_version") not in {"1.0", "2.0", "3.0", "4.0"} or composition_plan.get("status") != "PASS":
        raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
    try:
        verify_composition_replay_lock(
            composition_plan, catalog=catalog, component_profiles=component_profiles,
        )
    except ValueError as exc:
        raise PhysicalAdapterError(str(exc)) from exc
    page_by_id, region_by_id = _page_lookup(catalog)
    source_paths = resolve_catalog_sources(
        catalog, private_source_root=private_source_root,
        required_package_hashes=_component_source_hashes(
            composition_plan, component_profiles=component_profiles,
        ),
    )
    context = AssemblyImportContext()
    slides: list[dict[str, Any]] = []
    seen_slide_ids: set[str] = set()
    region_count = 0
    for ordinal, selected in enumerate(composition_plan.get("slides", []), start=1):
        if not isinstance(selected, Mapping):
            raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
        slide_id, source = selected.get("slide_id"), selected.get("source")
        if not isinstance(slide_id, str) or not slide_id or slide_id in seen_slide_ids or not isinstance(source, Mapping):
            raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
        seen_slide_ids.add(slide_id)
        page_id = source.get("page_id")
        page = page_by_id.get(str(page_id))
        package_sha = str(source.get("package_sha256", ""))
        slide_number = source.get("slide_number")
        if (
            page is None
            or package_sha != page.get("package_sha256")
            or slide_number != page.get("slide_number")
            or package_sha not in source_paths
            or type(slide_number) is not int
        ):
            raise PhysicalAdapterError("CATALOG_SOURCE_DRIFT")
        if not materialization_eligible(page):
            raise PhysicalAdapterError("CATALOG_MATERIALIZATION_INELIGIBLE")
        _, graph = context.graph_for(source_paths[package_sha], package_sha, slide_number)
        slots, nested_alias_slot_ids = _deduplicate_nested_alias_slots(
            _discover_slots(graph.slide_xml.decode("utf-8", errors="replace")),
        )
        if not slots:
            raise PhysicalAdapterError("SOURCE_PAGE_HAS_NO_EDITABLE_TEXT")
        try:
            with zipfile.ZipFile(source_paths[package_sha], "r") as archive:
                governed_inventory = _compile_governed_content_inventory(
                    archive, slide_number,
                )
        except (OSError, zipfile.BadZipFile) as exc:
            raise PhysicalAdapterError("SOURCE_PACKAGE_UNREADABLE") from exc
        if not governed_inventory.get("complete"):
            raise PhysicalAdapterError("SOURCE_CONTENT_INVENTORY_INCOMPLETE")
        structured_contract = contract_for_source(package_sha, int(slide_number))
        if governed_inventory.get("content_slot_count", 0) and structured_contract is None:
            raise PhysicalAdapterError(
                f"STRUCTURED_DATA_CONTRACT_UNAVAILABLE:slide_id={slide_id}"
            )
        slots_by_id = {slot.slot_id: slot for slot in slots}
        source_regions = source.get("region_ids")
        if not isinstance(source_regions, list):
            raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
        # A component host anchor is an integrity-locked reservation, not an
        # editable host text surface.  Publishing or clearing it before the
        # importer swaps it out changes its hash and must therefore be
        # rejected.  Resolve the opaque authority privately here and remove
        # only its certified member shapes from the ordinary preflight API.
        component_assembly = source.get("component_assembly")
        reserved_host_slot_ids: set[str] = set()
        cardinality_cleanup_specs = _timeline_cardinality_cleanup_specs(
            private_source_root=private_source_root, page_id=str(page_id),
            role=str(selected.get("role", "")),
            minimum_capacity=_requested_minimum_capacity(selected),
        )
        reserved_host_slot_ids.update(
            f"shape_{shape_id}"
            for cleanup in cardinality_cleanup_specs
            for shape_id in cleanup.shape_ids
        )
        if component_assembly is not None:
            if component_profiles is None or not isinstance(component_assembly, Mapping):
                raise PhysicalAdapterError("COMPONENT_PROFILE_REQUIRED")
            try:
                placements = _component_placements(source, component_profiles=component_profiles)
            except ComponentProfileError as exc:
                raise PhysicalAdapterError(str(exc)) from exc
            reserved_host_slot_ids.update({
                f"shape_{shape_id}"
                for anchor, _component in placements
                for shape_id in anchor.shape_ids
            })
            reserved_host_slot_ids.update(
                f"shape_{shape_id}"
                for cleanup in _host_cleanup_specs(placements)
                for shape_id in cleanup.shape_ids
            )
        selected_shape_ids: set[str] = set()
        for region_id in source_regions:
            region = region_by_id.get(str(region_id))
            if region is None or region.get("page_id") != page_id:
                raise PhysicalAdapterError("CATALOG_REGION_MISSING")
            raw_shape_ids = region.get("editable_shape_ids")
            if not isinstance(raw_shape_ids, list) or not raw_shape_ids:
                raise PhysicalAdapterError("TEXT_REGION_EMPTY")
            selected_shape_ids.update(
                f"shape_{raw_shape_id}" for raw_shape_id in raw_shape_ids
                if f"shape_{raw_shape_id}" not in reserved_host_slot_ids
            )
        fragment_regions = [
            fragment for fragment in _fragment_title_regions(
                slots, package_sha256=package_sha, slide_number=slide_number,
            )
            if all(slot.slot_id in selected_shape_ids for slot in fragment["slots"])
        ]
        fragment_shape_ids = {
            slot.slot_id for fragment in fragment_regions for slot in fragment["slots"]
        }
        regions: list[dict[str, Any]] = []
        for region_id in source_regions:
            region = region_by_id.get(str(region_id))
            if region is None or region.get("page_id") != page_id:
                raise PhysicalAdapterError("CATALOG_REGION_MISSING")
            raw_shape_ids = region.get("editable_shape_ids")
            if not isinstance(raw_shape_ids, list) or not raw_shape_ids:
                raise PhysicalAdapterError("TEXT_REGION_EMPTY")
            shape_slots: list[dict[str, Any]] = []
            for raw_shape_id in raw_shape_ids:
                slot_id = f"shape_{raw_shape_id}"
                if slot_id in reserved_host_slot_ids:
                    continue
                slot = slots_by_id.get(slot_id)
                if slot is None:
                    if slot_id in nested_alias_slot_ids:
                        # A duplicate effect layer has no client-facing
                        # component contract. It is safely cleared later as
                        # unbound source content.
                        continue
                    raise PhysicalAdapterError(
                        "TEXT_SLOT_UNRESOLVED"
                        f":slide_id={slide_id}:region_id={region['region_id']}:shape_id={slot_id}"
                    )
                # Fragmented title letters are exposed only through their
                # composite semantic region below.  Publishing them as normal
                # one-character labels would let an agent destroy the lockup.
                if slot_id in fragment_shape_ids:
                    continue
                shape_slots.append({
                    "shape_id": slot_id,
                    "native_capacity": slot.max_chars,
                    "semantic_role": slot.semantic_role,
                    "binding_role": _client_binding_role(
                        slot, declared_role=str(selected.get("role", "")),
                    ),
                })
            if not shape_slots:
                continue
            native_capacity = min(item["native_capacity"] for item in shape_slots)
            regions.append({
                "region_id": str(region["region_id"]),
                "native_capacity": native_capacity,
                "shape_slots": shape_slots,
            })
            region_count += 1
        for fragment in fragment_regions:
            regions.append({
                "region_id": fragment["region_id"],
                "native_capacity": fragment["native_capacity"],
                "semantic_roles": ["title"],
                "fragment_group": True,
                "fragment_count": fragment["native_capacity"],
            })
            region_count += 1
        if component_assembly is not None:
            if component_profiles is None or not isinstance(component_assembly, Mapping):
                raise PhysicalAdapterError("COMPONENT_PROFILE_REQUIRED")
            try:
                placements = _component_placements(source, component_profiles=component_profiles)
            except ComponentProfileError as exc:
                raise PhysicalAdapterError(str(exc)) from exc
            # Resolve the private source closure now. This verifies every
            # field capacity against its actual native text shape before the
            # value-free field API reaches the outline binder.
            resolve_component_import_specs(
                source, component_profiles=component_profiles,
                source_paths=source_paths, context=context,
            )
            for _anchor, component in placements:
                for field in component.fields:
                    regions.append({
                        "region_id": f"{component.component_id}.{field.field_id}",
                        "native_capacity": field.max_chars,
                        "semantic_roles": [field.semantic_role],
                        "component_key": f"{component.component_id}.{field.field_id}",
                        "component_binding": {
                            "component_id": component.component_id,
                            "field_id": field.field_id,
                        },
                    })
                    region_count += 1
        # Publish a stable, geometry-free component key for every writable
        # native surface. The client model may select ``label.03`` or
        # ``metric.05`` but never sees a source shape ID or a coordinate; the
        # physical adapter remains the sole mapper to the actual template.
        # Ordering is the source page's native drawing/reading order. Grouped
        # OOXML children can share local coordinates, so bbox sorting would
        # otherwise scramble a dashboard's visible card sequence.
        component_contract: list[dict[str, Any]] = []
        native_group_by_region: dict[str, tuple[int, str] | None] = {}
        for role in ("title", "label", "metric", "body"):
            candidates: list[tuple[int, str, dict[str, Any]]] = []
            for region in regions:
                region_roles = (
                    [slot["binding_role"] for slot in region.get("shape_slots", [])]
                    or list(region.get("semantic_roles", []))
                )
                if role not in region_roles:
                    continue
                raw_shape_slots = region.get("shape_slots", [])
                if raw_shape_slots:
                    raw_shape_id = raw_shape_slots[0].get("shape_id")
                    slot = slots_by_id.get(str(raw_shape_id))
                    order = slot.reading_order if slot is not None else 10**9
                    native_group_by_region[str(region["region_id"])] = (
                        (slot.reading_order, slot.group_id)
                        if slot is not None and isinstance(slot.group_id, str) and slot.group_id
                        else None
                    )
                else:
                    # Fragment groups retain their first source-character's
                    # native reading order.
                    fragment = next(
                        (item for item in fragment_regions if item["region_id"] == region["region_id"]),
                        None,
                    )
                    order = fragment["slots"][0].reading_order if fragment is not None else 10**9
                    native_group_by_region[str(region["region_id"])] = None
                candidates.append((int(order), str(region["region_id"]), region))
            for index, (_order, _region_id, region) in enumerate(sorted(candidates), start=1):
                key = f"{role}.{index:02d}"
                region["component_key"] = key
                component_contract.append({
                    "component_key": key,
                    "semantic_role": role,
                    "native_capacity": region["native_capacity"],
                    "fragment_group": bool(region.get("fragment_group", False)),
                })
        # Native groups express a template designer's visual component
        # grammar (for example label + value in the same KPI card). Publish
        # only deterministic opaque aliases, never source group IDs or any
        # geometry. Single-member groups are not useful to a planner.
        members_by_native_group: dict[str, list[tuple[int, dict[str, Any]]]] = {}
        by_key = {entry["component_key"]: entry for entry in component_contract}
        for region in regions:
            native_group = native_group_by_region.get(str(region["region_id"]))
            key = region.get("component_key")
            if native_group is None or not isinstance(key, str):
                continue
            _order, raw_group = native_group
            members_by_native_group.setdefault(raw_group, []).append((native_group[0], by_key[key]))
        component_groups: list[dict[str, Any]] = []
        for group_index, members in enumerate(
            sorted(
                (items for items in members_by_native_group.values() if len(items) >= 2),
                key=lambda items: min(item[0] for item in items),
            ),
            start=1,
        ):
            group_key = f"group.{group_index:02d}"
            ordered_members = [entry for _order, entry in sorted(members)]
            for entry in ordered_members:
                entry["component_group"] = group_key
            member_roles = [str(entry["semantic_role"]) for entry in ordered_members]
            if "metric" in member_roles and "label" in member_roles:
                group_intent = "metric-label-card"
            elif "body" in member_roles and "label" in member_roles:
                group_intent = "labelled-content-unit"
            elif all(role == "label" for role in member_roles):
                group_intent = "paired-label-unit"
            else:
                group_intent = "linked-text-unit"
            component_groups.append({
                "component_group": group_key,
                "component_keys": [entry["component_key"] for entry in ordered_members],
                # A role-only intent gives the author a useful composition
                # cue without disclosing private text, coordinates or raw
                # drawing/group identifiers.
                "component_intent": group_intent,
            })
        shape_to_component: dict[str, str] = {}
        for region in regions:
            component_key = region.get("component_key")
            if not isinstance(component_key, str):
                continue
            for shape_slot in region.get("shape_slots", []):
                shape_id = shape_slot.get("shape_id")
                if isinstance(shape_id, str):
                    shape_to_component[shape_id] = component_key
        automatic_sequence_groups = _automatic_sequence_component_groups(
            slots,
            declared_role=(
                str(selected.get("role"))
                if isinstance(selected.get("role"), str) else None
            ),
            shape_to_component=shape_to_component,
        )
        if automatic_sequence_groups:
            automatic_keys = {
                component_key
                for group in automatic_sequence_groups
                for component_key in group["component_keys"]
            }
            component_groups = [
                group for group in component_groups
                if not automatic_keys.intersection(group["component_keys"])
            ]
            for entry in component_contract:
                if entry["component_key"] in automatic_keys:
                    entry.pop("component_group", None)
            for group in automatic_sequence_groups:
                fields = group["component_fields"]
                for member_index, component_key in enumerate(group["component_keys"]):
                    by_key[component_key]["component_group"] = group["component_group"]
                    by_key[component_key]["component_field"] = fields[member_index]
            component_groups.extend(automatic_sequence_groups)
        curated_groups = _curated_component_groups(
            private_source_root=private_source_root,
            package_sha256=package_sha,
            slide_number=int(slide_number),
            shape_to_component=shape_to_component,
        )
        if curated_groups:
            curated_keys = {
                component_key
                for group in curated_groups
                for component_key in group["component_keys"]
            }
            # A hand-curated visual card supersedes any partial native group
            # touching it. Leaving both published would let the model satisfy
            # one incomplete view of the same visual component.
            component_groups = [
                group for group in component_groups
                if not curated_keys.intersection(group["component_keys"])
            ]
            for entry in component_contract:
                if entry["component_key"] in curated_keys:
                    entry.pop("component_group", None)
            existing_group_keys = {group["component_group"] for group in component_groups}
            if existing_group_keys.intersection(
                group["component_group"] for group in curated_groups
            ):
                raise PhysicalAdapterError("CURATED_COMPONENT_ANNOTATION_GROUP_COLLISION")
            for group in curated_groups:
                fields = group.get("component_fields")
                for member_index, component_key in enumerate(group["component_keys"]):
                    by_key[component_key]["component_group"] = group["component_group"]
                    if isinstance(fields, list):
                        by_key[component_key]["component_field"] = fields[member_index]
            component_groups.extend(curated_groups)
        slides.append({
            "slide_id": slide_id,
            # The declared role is already validated by composition.  It is
            # value-free metadata, but lets downstream binding distinguish a
            # dense generic card page from a specialised roadmap/process
            # surface whose many native labels include visual waypoints and
            # ornamental numbering rather than client-copy obligations.
            "role": selected.get("role"),
            "ordinal": ordinal,
            "catalog_page_id": str(page_id),
            "source": {
                "package_sha256": package_sha,
                "slide_number": slide_number,
                "source_slide_sha256": graph.slide_sha,
            },
            "regions": regions,
            "component_contract": component_contract,
            "component_groups": component_groups,
            "content_contract": {
                role: sum(
                    1
                    for region in regions
                    for slot_role in (
                        [slot["binding_role"] for slot in region.get("shape_slots", [])]
                        or list(region.get("semantic_roles", []))
                    )
                    if slot_role == role
                )
                for role in ("title", "label", "metric", "body")
            },
            "governed_content_contract": (
                {
                    "requires_structured_data": True,
                    "governed_content_slot_count": governed_inventory["content_slot_count"],
                    "data_contract": structured_contract.public_dict(),
                }
                if structured_contract is not None
                else {
                    "requires_structured_data": False,
                    "governed_content_slot_count": 0,
                }
            ),
        })
    return {
        "schema_version": "1.0",
        "status": "PASS",
        "composition_plan_sha256": composition_plan_sha256(composition_plan),
        "slide_count": len(slides),
        "region_count": region_count,
        "slides": slides,
    }


def _asset_manifest(
    request: Mapping[str, Any], asset_paths: Mapping[str, Path | str], workspace: Path,
) -> tuple[Path, str]:
    assets = request.get("assets")
    if not isinstance(assets, list):
        raise PhysicalAdapterError("ADAPTATION_REQUEST_INVALID")
    bindings: dict[str, Any] = {}
    for item in assets:
        if not isinstance(item, Mapping) or not isinstance(item.get("asset_id"), str) or not isinstance(item.get("sha256"), str):
            raise PhysicalAdapterError("ADAPTATION_REQUEST_INVALID")
        asset_id, expected = str(item["asset_id"]), str(item["sha256"])
        raw_path = asset_paths.get(asset_id)
        if raw_path is None:
            continue
        path = Path(raw_path).expanduser().resolve(strict=False)
        if path.is_symlink() or not path.is_file() or _sha256_file(path) != expected:
            raise PhysicalAdapterError("CLIENT_ASSET_DRIFT")
        try:
            from PIL import Image
            with Image.open(path) as image:
                width, height = image.size
        except Exception as exc:  # Pillow's concrete exceptions are optional.
            raise PhysicalAdapterError("CLIENT_ASSET_IMAGE_UNREADABLE") from exc
        bindings[asset_id] = {
            "path": str(path),
            "sha256": expected,
            "record": {
                "id": asset_id,
                "kind": "image",
                "quality": 1.0,
                "source": "client-provided",
                "license": "client-provided",
                "retrieved_at": "local",
                "width_px": width,
                "height_px": height,
            },
        }
    manifest = workspace / "asset-manifest.v1.json"
    return manifest, _write_json(manifest, {"schema_version": "1.0", "bindings": bindings})


@dataclass(frozen=True)
class PhysicalAdapterResult:
    plan: AssemblyPlan
    library_index_sha256: str
    fact_store_path: Path
    fact_store_sha256: str
    asset_manifest_path: Path
    asset_manifest_sha256: str
    connective_copy_path: Path
    connective_copy_sha256: str
    lineage: Mapping[str, Any]


def compile_physical_adapter(
    composition_plan: Mapping[str, Any],
    adaptation_plan: Mapping[str, Any],
    adaptation_request: Mapping[str, Any],
    *,
    catalog: Mapping[str, Any],
    private_source_root: Path | str,
    workspace: Path | str,
    asset_paths: Mapping[str, Path | str] | None = None,
    component_profiles: ComponentProfileIndex | None = None,
) -> PhysicalAdapterResult:
    """Compile one locked composition/adaptation pair to an OPC AssemblyPlan."""

    if composition_plan.get("schema_version") not in {"1.0", "2.0", "3.0", "4.0"} or composition_plan.get("status") != "PASS":
        raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
    try:
        verify_composition_replay_lock(
            composition_plan, catalog=catalog, component_profiles=component_profiles,
        )
    except ValueError as exc:
        raise PhysicalAdapterError(str(exc)) from exc
    if adaptation_plan.get("schema_version") != "1.0" or adaptation_plan.get("status") != "PASS":
        raise PhysicalAdapterError("ADAPTATION_PLAN_INVALID")
    if adaptation_plan.get("composition_plan_sha256") != composition_plan_sha256(composition_plan):
        raise PhysicalAdapterError("ADAPTATION_PLAN_DRIFT")
    if adaptation_plan.get("adaptation_request_sha256") != adaptation_request_sha256(adaptation_request):
        raise PhysicalAdapterError("ADAPTATION_REQUEST_DRIFT")
    # Recompilation proves the values have not been decoupled from the ID-only plan.
    # Recompute the private source-authoritative preflight whenever the
    # compiled request relies on a physical-only component contract.  Virtual
    # fragment-title regions are one such contract, but ordinary
    # ``component_key`` bindings are also assigned from the native preflight.
    # Omitting that preflight during this replay made a valid component-bound
    # plan fail closed as COMPONENT_BINDING_DRIFT at assembly time.
    requires_native_contract_preflight = any(
        isinstance(binding, Mapping)
        and (
            binding.get("operation") == "replace_fragment_text"
            or binding.get("component_key") is not None
        )
        for binding in adaptation_request.get("bindings", ())
    )
    expected_preflight = (
        preflight_native_slots(
            composition_plan, catalog=catalog,
            private_source_root=private_source_root, component_profiles=component_profiles,
        )
        if requires_native_contract_preflight else None
    )
    expected_adaptation = compile_adaptation(
        composition_plan, catalog=catalog, request=adaptation_request,
        preflight=expected_preflight, component_profiles=component_profiles,
    )
    if serialize_adaptation_plan(expected_adaptation) != serialize_adaptation_plan(adaptation_plan):
        raise PhysicalAdapterError("ADAPTATION_REQUEST_DRIFT")

    stage = Path(workspace).expanduser().resolve(strict=False)
    if stage.is_symlink():
        raise PhysicalAdapterError("WORKSPACE_INVALID")
    stage.mkdir(parents=True, exist_ok=True)
    page_by_id, region_by_id = _page_lookup(catalog)
    source_paths = resolve_catalog_sources(
        catalog, private_source_root=private_source_root,
        required_package_hashes=_component_source_hashes(
            composition_plan, component_profiles=component_profiles,
        ),
    )
    request_facts = _request_facts(adaptation_request)
    structured_requests = _structured_data_requests(adaptation_request)
    operations_by_slide: dict[str, list[Mapping[str, Any]]] = {}
    for operation in adaptation_plan.get("operations", []):
        if not isinstance(operation, Mapping) or not isinstance(operation.get("slide_id"), str):
            raise PhysicalAdapterError("ADAPTATION_PLAN_INVALID")
        operations_by_slide.setdefault(str(operation["slide_id"]), []).append(operation)

    context = AssemblyImportContext()
    fact_records: dict[str, dict[str, Any]] = {}
    targets: list[AssemblyTargetSlide] = []
    lineage_slides: list[dict[str, Any]] = []
    for ordinal, selected in enumerate(composition_plan.get("slides", []), start=1):
        if not isinstance(selected, Mapping):
            raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
        slide_id = selected.get("slide_id")
        source = selected.get("source")
        if not isinstance(slide_id, str) or not isinstance(source, Mapping):
            raise PhysicalAdapterError("COMPOSITION_PLAN_INVALID")
        page_id = source.get("page_id")
        page = page_by_id.get(str(page_id))
        if page is None:
            raise PhysicalAdapterError("CATALOG_PAGE_MISSING")
        if not materialization_eligible(page):
            raise PhysicalAdapterError("CATALOG_MATERIALIZATION_INELIGIBLE")
        package_sha = str(source.get("package_sha256", ""))
        slide_number = source.get("slide_number")
        if package_sha != page.get("package_sha256") or slide_number != page.get("slide_number") or package_sha not in source_paths:
            raise PhysicalAdapterError("CATALOG_SOURCE_DRIFT")
        source_path = source_paths[package_sha]
        _, graph = context.graph_for(source_path, package_sha, int(slide_number))
        all_slots = _discover_slots(graph.slide_xml.decode("utf-8", errors="replace"))
        slots, nested_alias_slot_ids = _deduplicate_nested_alias_slots(all_slots)
        if not slots:
            raise PhysicalAdapterError("SOURCE_PAGE_HAS_NO_EDITABLE_TEXT")
        slots_by_id = {slot.slot_id: slot for slot in slots}
        fragment_regions = {
            str(fragment["region_id"]): fragment
            for fragment in _fragment_title_regions(
                slots, package_sha256=package_sha, slide_number=int(slide_number),
            )
        }
        legacy_page_id = f"{package_sha}:{int(slide_number):03d}"
        try:
            with zipfile.ZipFile(source_path, "r") as archive:
                governed_content_inventory = _compile_governed_content_inventory(
                    archive, int(slide_number),
                )
        except (OSError, zipfile.BadZipFile) as exc:
            raise PhysicalAdapterError("SOURCE_PACKAGE_UNREADABLE") from exc
        if not governed_content_inventory.get("complete"):
            raise PhysicalAdapterError("SOURCE_CONTENT_INVENTORY_INCOMPLETE")
        structured_contract = contract_for_source(package_sha, int(slide_number))
        requires_structured_data = bool(
            governed_content_inventory.get("content_slot_count", 0)
        )
        if requires_structured_data and structured_contract is None:
            raise PhysicalAdapterError("STRUCTURED_DATA_CONTRACT_UNAVAILABLE")
        template = PageTemplate(
            schema_version="1.0",
            page_id=legacy_page_id,
            package_sha256=package_sha,
            slide_number=int(slide_number),
            source_path=str(source_path),
            source_sha256=package_sha,
            source_slide_sha256=graph.slide_sha,
            page_role=str(selected.get("role", "content")),
            category_names=(str(page.get("category", "unknown")),),
            # Phase 51 has already admitted this page to the locked art-direction
            # family.  The physical importer uses this canonical family ID only
            # for cohesion verification; it must not re-derive a visual choice.
            style_cluster_id=str(composition_plan.get("art_direction", {}).get("anchor_style_signature", "pptx-studio")),
            deck_family_id=str(page.get("deck_id", "unknown")),
            theme_palette=tuple(str(item) for item in page.get("style", {}).get("palette", []) if isinstance(item, str)),
            capacity={"max_text_chars": sum(slot.max_chars for slot in slots), "max_text_runs": len(slots)},
            editability="native_editable",
            certification="certified",
            visual_quality=float(page.get("render", {}).get("visual_quality", 1.0)),
            structure={"catalog_page_id": str(page_id)},
            slot_graph=_slot_graph(slots),
            requires_customer_asset=False,
            media_retention_policy="preserve",
            pool="direct-use",
            decision="certified",
            direct_use=True,
            eligibility_known=True,
            governed_content_inventory=governed_content_inventory,
        )
        component_assembly = source.get("component_assembly")
        selected_components: dict[str, Any] = {}
        reserved_host_slot_ids: set[str] = set()
        component_placements: tuple[tuple[Any, Any], ...] = ()
        cardinality_cleanup_specs = _timeline_cardinality_cleanup_specs(
            private_source_root=private_source_root, page_id=str(page_id),
            role=str(selected.get("role", "")),
            minimum_capacity=_requested_minimum_capacity(selected),
        )
        reserved_host_slot_ids.update(
            f"shape_{shape_id}"
            for cleanup in cardinality_cleanup_specs
            for shape_id in cleanup.shape_ids
        )
        if component_assembly is not None:
            if component_profiles is None or not isinstance(component_assembly, Mapping):
                raise PhysicalAdapterError("COMPONENT_PROFILE_REQUIRED")
            try:
                component_placements = _component_placements(
                    source, component_profiles=component_profiles,
                )
            except ComponentProfileError as exc:
                raise PhysicalAdapterError(str(exc)) from exc
            selected_components = {
                component.component_id: component
                for _anchor, component in component_placements
            }
            reserved_host_slot_ids.update({
                f"shape_{shape_id}"
                for anchor, _component in component_placements
                for shape_id in anchor.shape_ids
            })
            reserved_host_slot_ids.update(
                f"shape_{shape_id}"
                for cleanup in _host_cleanup_specs(component_placements)
                for shape_id in cleanup.shape_ids
            )
            # The anchor is intentionally removed during physical component
            # import, so it cannot remain in the host template's required
            # editable-slot graph.  All ordinary retained host text slots
            # continue to have the standard complete-binding contract.
        if reserved_host_slot_ids:
            template = replace(
                template,
                slot_graph=_slot_graph(
                    tuple(slot for slot in slots if slot.slot_id not in reserved_host_slot_ids),
                ),
            )
        bindings: dict[str, str] = {}
        specs: dict[str, TextBindingSpec] = {}
        template_repairs: list[dict[str, str]] = []
        source_text_counts = Counter(
            "".join(slot.text.split()) for slot in slots if slot.text.strip()
        )
        for slot in all_slots:
            if slot.slot_id in reserved_host_slot_ids:
                # The exact anchor bytes are the component importer authority.
                # It will remove this reservation only after the hash check.
                continue
            compact_source_text = "".join(slot.text.split())
            if slot.slot_id in nested_alias_slot_ids:
                bindings[slot.slot_id] = ""
                specs[slot.slot_id] = TextBindingSpec("", (), "clear")
                template_repairs.append({
                    "shape_id": slot.slot_id,
                    "kind": "nested-alias-source-copy",
                })
                continue
            clear_reason = _unbound_template_clear_reason(
                slot.text,
                occurrence_count=source_text_counts[compact_source_text],
                declared_role=str(selected.get("role", "content")),
            )
            if clear_reason == "decorative-watermark-retain":
                bindings[slot.slot_id] = slot.text
                specs[slot.slot_id] = TextBindingSpec(slot.text, (), "chrome-retain")
                template_repairs.append({
                    "shape_id": slot.slot_id,
                    "kind": clear_reason,
                })
                continue
            if clear_reason is not None:
                bindings[slot.slot_id] = ""
                specs[slot.slot_id] = TextBindingSpec("", (), "clear")
                template_repairs.append({
                    "shape_id": slot.slot_id,
                    "kind": clear_reason,
                })
                continue
            fact_id, record = _source_fact(slot.text)
            fact_records.setdefault(fact_id, record)
            bindings[slot.slot_id] = slot.text
            specs[slot.slot_id] = TextBindingSpec(slot.text, (fact_id,), "auto")

        slide_lineage: dict[str, Any] = {
            "slide_id": slide_id,
            "ordinal": ordinal,
            "catalog_page_id": page_id,
            "source": {"package_sha256": package_sha, "slide_number": int(slide_number), "source_slide_sha256": graph.slide_sha},
            "text_bindings": [],
            "asset_bindings": [],
            "structured_data_bindings": [],
            "template_repairs": template_repairs,
        }
        asset_specs: dict[str, AssetBindingSpec] = {}
        governed_specs: dict[str, TextBindingSpec] = {}
        structured_fact_ids: set[str] = set()
        component_fact_ids: set[str] = set()
        component_text_specs: dict[str, dict[int, TextBindingSpec]] = {}
        for operation in operations_by_slide.get(slide_id, []):
            operation_kind = operation.get("operation")
            if operation_kind == "replace_text":
                region = region_by_id.get(str(operation.get("region_id")))
                fact_ref = operation.get("fact_id")
                if region is None or region.get("page_id") != page_id or not isinstance(fact_ref, str) or fact_ref not in request_facts:
                    raise PhysicalAdapterError("TEXT_OPERATION_DRIFT")
                value = request_facts[fact_ref]
                physical_fact_id, record = _source_fact(value)
                fact_records.setdefault(physical_fact_id, record)
                raw_shape_ids = region.get("editable_shape_ids")
                if not isinstance(raw_shape_ids, list) or not raw_shape_ids:
                    raise PhysicalAdapterError("TEXT_REGION_EMPTY")
                for raw_shape_id in raw_shape_ids:
                    slot_id = f"shape_{raw_shape_id}"
                    slot = slots_by_id.get(slot_id)
                    requested_chars = len("".join(value.split()))
                    if slot is None:
                        raise PhysicalAdapterError(
                            "TEXT_SLOT_UNRESOLVED"
                            f":slide_id={slide_id}:region_id={region['region_id']}"
                            f":shape_id={slot_id}:fact_id={fact_ref}"
                        )
                    if requested_chars > slot.max_chars:
                        # Catalog capacity is deliberately a fast conservative
                        # retrieval signal. The source slide is authoritative at
                        # assembly time, so report the exact non-secret binding
                        # identifier and native capacity rather than forcing an
                        # agent to guess which value must be shortened/split.
                        raise PhysicalAdapterError(
                            "TEXT_SLOT_CAPACITY_EXCEEDED"
                            f":slide_id={slide_id}:region_id={region['region_id']}"
                            f":shape_id={slot_id}:fact_id={fact_ref}"
                            f":requested_chars={requested_chars}:native_capacity={slot.max_chars}"
                        )
                    bindings[slot_id] = value
                    # Native capacity was already checked above.  Use the
                    # bounded variant for ordinary replacements: sample copy
                    # such as ``1`` may become ``1.5``, but it must not fall
                    # to the generic 40% emergency font scale and detach from
                    # its adjacent unit lockup.
                    specs[slot_id] = TextBindingSpec(value, (physical_fact_id,), "auto", "safe-shrink-to-fit")
                    slide_lineage["text_bindings"].append({"region_id": region["region_id"], "shape_id": slot_id, "fact_id": fact_ref, "replacement_sha256": _sha256_bytes(value.encode("utf-8"))})
            elif operation_kind == "replace_fragment_text":
                fragment = fragment_regions.get(str(operation.get("region_id")))
                fact_ref = operation.get("fact_id")
                if fragment is None or not isinstance(fact_ref, str) or fact_ref not in request_facts:
                    raise PhysicalAdapterError("FRAGMENT_TEXT_OPERATION_DRIFT")
                value = request_facts[fact_ref]
                characters = list(value)
                fragment_slots = tuple(fragment["slots"])
                if len(characters) > len(fragment_slots):
                    raise PhysicalAdapterError(
                        "FRAGMENT_TITLE_CAPACITY_EXCEEDED"
                        f":slide_id={slide_id}:region_id={fragment['region_id']}"
                        f":fact_id={fact_ref}:requested_chars={len(characters)}"
                        f":native_capacity={len(fragment_slots)}"
                    )
                physical_fact_id, record = _source_fact(value)
                fact_records.setdefault(physical_fact_id, record)
                shape_ids: list[str] = []
                for index, slot in enumerate(fragment_slots):
                    replacement = characters[index] if index < len(characters) else ""
                    if replacement:
                        fragment_fact_id, fragment_record = _source_fact(replacement)
                        fact_records.setdefault(fragment_fact_id, fragment_record)
                        fragment_fact_refs = (fragment_fact_id,)
                    else:
                        fragment_fact_refs = ()
                    bindings[slot.slot_id] = replacement
                    specs[slot.slot_id] = TextBindingSpec(
                        replacement,
                        fragment_fact_refs,
                        "auto" if replacement else "clear",
                        "safe-shrink-to-fit" if replacement else "preserve",
                    )
                    shape_ids.append(slot.slot_id)
                slide_lineage.setdefault("fragment_title_bindings", []).append({
                    "region_id": fragment["region_id"],
                    "shape_ids": shape_ids,
                    "fact_id": fact_ref,
                    "replacement_sha256": _sha256_bytes(value.encode("utf-8")),
                })
            elif operation_kind == "replace_asset":
                raw_shape_id = operation.get("shape_id")
                asset_id = operation.get("asset_id")
                slot_id = f"shape_{raw_shape_id}"
                if not isinstance(raw_shape_id, str) or not isinstance(asset_id, str):
                    raise PhysicalAdapterError("ASSET_OPERATION_DRIFT")
                asset_specs[slot_id] = AssetBindingSpec(asset_id, "cover")
                slide_lineage["asset_bindings"].append({"shape_id": slot_id, "asset_id": asset_id, "asset_sha256": operation.get("asset_sha256")})
            elif operation_kind == "replace_component_text":
                component_id, field_id, fact_ref = (
                    operation.get("component_id"), operation.get("field_id"), operation.get("fact_id"),
                )
                if (
                    not isinstance(component_id, str)
                    or not isinstance(field_id, str)
                    or not isinstance(fact_ref, str)
                    or fact_ref not in request_facts
                    or component_id not in selected_components
                ):
                    raise PhysicalAdapterError("COMPONENT_TEXT_OPERATION_DRIFT")
                component = selected_components[component_id]
                field = next((item for item in component.fields if item.field_id == field_id), None)
                if field is None:
                    raise PhysicalAdapterError("COMPONENT_FIELD_UNKNOWN")
                value = request_facts[fact_ref]
                if len("".join(value.split())) > field.max_chars:
                    raise PhysicalAdapterError("COMPONENT_TEXT_CAPACITY_EXCEEDED")
                physical_fact_id, record = _source_fact(value)
                fact_records.setdefault(physical_fact_id, record)
                component_fact_ids.add(physical_fact_id)
                by_shape = component_text_specs.setdefault(component_id, {})
                if field.shape_id in by_shape:
                    raise PhysicalAdapterError("COMPONENT_TEXT_BINDING_DUPLICATE")
                by_shape[field.shape_id] = TextBindingSpec(
                    value, (physical_fact_id,), "auto", "safe-shrink-to-fit",
                )
                slide_lineage.setdefault("component_text_bindings", []).append({
                    "component_id": component_id, "field_id": field_id,
                    "fact_id": fact_ref, "replacement_sha256": _sha256_bytes(value.encode("utf-8")),
                })
            elif operation_kind == "replace_structured_data":
                contract_id = operation.get("contract_id")
                request_entry = structured_requests.get(slide_id)
                if (
                    not requires_structured_data
                    or not isinstance(contract_id, str)
                    or request_entry is None
                    or request_entry.get("contract_id") != contract_id
                    or structured_contract is None
                    or contract_by_id(contract_id) != structured_contract
                ):
                    raise PhysicalAdapterError("STRUCTURED_DATA_OPERATION_DRIFT")
                values = request_entry["values"]
                try:
                    replacements = expand_contract_values(structured_contract, values)
                    visible_replacements = expand_contract_text_values(
                        structured_contract, values,
                    )
                except StructuredDataError as exc:
                    raise PhysicalAdapterError(str(exc)) from exc
                inventory_binding_ids = {
                    str(record.get("peer_group_id"))
                    if isinstance(record.get("peer_group_id"), str) and record.get("peer_group_id")
                    else str(record.get("slot_id"))
                    for record in governed_content_inventory.get("slots", ())
                    if isinstance(record, Mapping) and isinstance(record.get("slot_id"), str)
                }
                if inventory_binding_ids != set(replacements):
                    raise PhysicalAdapterError("STRUCTURED_DATA_CONTRACT_SOURCE_DRIFT")
                for peer_group_id, value in replacements.items():
                    physical_fact_id, record = _source_fact(value)
                    fact_records.setdefault(physical_fact_id, record)
                    structured_fact_ids.add(physical_fact_id)
                    governed_specs[peer_group_id] = TextBindingSpec(
                        value, (physical_fact_id,), "auto",
                    )
                for slot_id, value in visible_replacements.items():
                    slot = slots_by_id.get(slot_id)
                    if slot is None:
                        raise PhysicalAdapterError("STRUCTURED_DATA_TEXT_SLOT_UNRESOLVED")
                    requested_chars = len("".join(value.split()))
                    if requested_chars > slot.max_chars:
                        raise PhysicalAdapterError(
                            "STRUCTURED_DATA_TEXT_SLOT_CAPACITY_EXCEEDED"
                            f":slide_id={slide_id}:shape_id={slot_id}"
                            f":requested_chars={requested_chars}:native_capacity={slot.max_chars}"
                        )
                    physical_fact_id, record = _source_fact(value)
                    fact_records.setdefault(physical_fact_id, record)
                    structured_fact_ids.add(physical_fact_id)
                    bindings[slot_id] = value
                    specs[slot_id] = TextBindingSpec(
                        value, (physical_fact_id,), "auto", "shrink-to-fit",
                    )
                slide_lineage["structured_data_bindings"].append({
                    "contract_id": contract_id,
                    "field_counts": operation.get("field_counts"),
                    "replacement_count": len(replacements) + len(visible_replacements),
                })
            else:
                raise PhysicalAdapterError("ADAPTATION_OPERATION_UNKNOWN")
        if requires_structured_data and not governed_specs:
            raise PhysicalAdapterError("STRUCTURED_DATA_BINDING_REQUIRED")
        if not requires_structured_data and governed_specs:
            raise PhysicalAdapterError("STRUCTURED_DATA_SOURCE_INVALID")
        distinct_client_fact_ids = {
            str(binding["fact_id"])
            for binding in slide_lineage["text_bindings"]
            if isinstance(binding, Mapping) and isinstance(binding.get("fact_id"), str)
        }
        distinct_client_fact_ids.update(
            str(binding["fact_id"])
            for binding in slide_lineage.get("fragment_title_bindings", [])
            if isinstance(binding, Mapping) and isinstance(binding.get("fact_id"), str)
        )
        distinct_client_fact_ids.update(structured_fact_ids)
        distinct_client_fact_ids.update(component_fact_ids)
        declared_role = str(selected.get("role", "content"))
        # A fully certified exact-deck reproduction retains its original
        # source order and may include a chart page with only a native heading
        # (the visible chart itself is a protected template graphic). Do not
        # pretend that six client facts can be made editable where only one
        # certified slot exists. Require a nonempty fact for every available
        # certified region instead; page/component assembly remains subject to
        # the normal role floor. The lineage makes this reduced editable
        # surface explicit for later visual/release review.
        if composition_plan.get("strategy") in {"exact_deck", "family_assembly"}:
            selected_region_ids = source.get("region_ids")
            if not isinstance(selected_region_ids, list) or not selected_region_ids:
                raise PhysicalAdapterError("COMPOSITION_SOURCE_REGIONS_INVALID")
            required_client_fact_count = max(1, min(
                minimum_distinct_client_facts(declared_role), len(selected_region_ids),
            ))
        else:
            required_client_fact_count = minimum_distinct_client_facts(declared_role)
        slide_lineage["binding_completeness"] = {
            "declared_role": declared_role,
            "distinct_client_fact_count": len(distinct_client_fact_ids),
            "required_distinct_client_fact_count": required_client_fact_count,
            "status": "PASS" if len(distinct_client_fact_ids) >= required_client_fact_count else "FAIL",
        }
        if len(distinct_client_fact_ids) < required_client_fact_count:
            # Intentionally expose IDs and counts only: source template copy,
            # client facts and private source paths are not diagnostics.
            raise PhysicalAdapterError(
                "CLIENT_BINDING_COMPLETENESS_INSUFFICIENT"
                f":slide_id={slide_id}:role={declared_role}"
                f":bound_distinct_facts={len(distinct_client_fact_ids)}"
                f":required_distinct_facts={required_client_fact_count}"
            )
        component_import_specs = tuple(
            replace(
                component,
                text_binding_specs=dict(component_text_specs.get(component_id, {})),
            )
            for component_id, component in zip(
                [component.component_id for _anchor, component in component_placements],
                resolve_component_import_specs(
                    source, component_profiles=component_profiles,
                    source_paths=source_paths, context=context,
                ),
                strict=True,
            )
        )
        if component_import_specs:
            slide_lineage["component_imports"] = [
                {
                    "component_id": component.component_id,
                    "host_anchor_id": anchor.host_anchor_id,
                    "source": {
                        "package_sha256": spec.source_package_sha256,
                        "slide_number": spec.source_slide_number,
                        "source_slide_sha256": spec.source_slide_sha256,
                    },
                    "bound_field_count": len(spec.text_binding_specs),
                }
                for (anchor, component), spec in zip(
                    component_placements,
                    component_import_specs,
                    strict=True,
                )
            ]
        targets.append(AssemblyTargetSlide(
            ordinal=ordinal,
            page_template=template,
            bindings=bindings,
            narrative_role=declared_role,
            title="",
            headline="",
            text_binding_specs=specs,
            text_binding_font_scales=_certified_metric_font_scales(
                package_sha256=package_sha,
                slide_number=int(slide_number),
                bindings=bindings,
            ) | _certified_fragment_font_scales(
                package_sha256=package_sha,
                slide_number=int(slide_number),
                bindings=bindings,
            ),
            governed_content_binding_specs=governed_specs,
            asset_binding_specs=asset_specs,
            component_import_specs=component_import_specs,
            host_cleanup_specs=_merge_cleanup_specs(
                cardinality_cleanup_specs, _host_cleanup_specs(component_placements),
            ),
        ))
        lineage_slides.append(slide_lineage)

    fact_store = {
        "schema_version": "1.0",
        "project": {"title": "PPTX Studio assembly", "objective": "physical assembly", "audience": "internal", "language": "und"},
        "sources": [{"id": "template-source", "kind": "manual", "locator": "private-template", "sha256": None}],
        "facts": [fact_records[key] for key in sorted(fact_records)],
    }
    fact_path = stage / "fact-store.v1.json"
    fact_sha = _write_json(fact_path, fact_store)
    asset_path, asset_sha = _asset_manifest(adaptation_request, asset_paths or {}, stage)
    connective_path = stage / "connective-copy.v1.json"
    connective_sha = _write_json(
        connective_path,
        {
            "schema_version": "1.0",
            "entries": [{"id": "connective-clear", "text": ""}],
        },
    )
    fingerprint = _sha256_bytes(_canonical_json({"catalog_id": catalog.get("catalog_id"), "composition": composition_plan_sha256(composition_plan), "adaptation": adaptation_plan.get("composition_plan_sha256")}))
    art = composition_plan.get("art_direction")
    theme_lock = None
    if isinstance(art, Mapping) and isinstance(art.get("theme_id"), str):
        brand = art.get("brand")
        try:
            theme_lock = compile_theme_lock(
                str(art["theme_id"]),
                brand=brand if isinstance(brand, Mapping) else None,
                energy_class=(
                    str(art["energy_class"])
                    if isinstance(art.get("energy_class"), str)
                    else None
                ),
            )
        except ThemeRestyleError as exc:
            raise PhysicalAdapterError(str(exc)) from exc
    plan = AssemblyPlan(
        schema_version="1.0",
        plan_id=f"pptx-studio-{fingerprint[:16]}",
        scenario_id="pptx-studio",
        dominant_style_cluster_id=str(composition_plan.get("art_direction", {}).get("anchor_style_signature", "pptx-studio")),
        created_at="2026-08-12T00:00:00Z",
        target_slide_count=len(targets),
        target_slides=tuple(targets),
        library_index_sha256=fingerprint,
        theme_lock=theme_lock,
        authority=AuthorityLock(str(fact_path), fact_sha, str(asset_path), asset_sha, str(connective_path), connective_sha),
    )
    lineage = {
        "schema_version": "1.0",
        "status": "PASS",
        "composition_plan_sha256": composition_plan_sha256(composition_plan),
        "adaptation_plan_sha256": _sha256_bytes(serialize_adaptation_plan(adaptation_plan).encode("utf-8")),
        "slides": lineage_slides,
    }
    return PhysicalAdapterResult(plan, fingerprint, fact_path, fact_sha, asset_path, asset_sha, connective_path, connective_sha, lineage)


def assemble_from_plans(
    composition_plan: Mapping[str, Any],
    adaptation_plan: Mapping[str, Any],
    adaptation_request: Mapping[str, Any],
    *,
    catalog: Mapping[str, Any],
    private_source_root: Path | str,
    workspace: Path | str,
    output_path: Path | str,
    asset_paths: Mapping[str, Path | str] | None = None,
    component_profiles: ComponentProfileIndex | None = None,
) -> tuple[PhysicalAssemblyReport, dict[str, Any]]:
    """Materialize a new editable PPTX and return evidence without client text."""

    compiled = compile_physical_adapter(
        composition_plan, adaptation_plan, adaptation_request,
        catalog=catalog, private_source_root=private_source_root, workspace=workspace,
        asset_paths=asset_paths, component_profiles=component_profiles,
    )
    report = assemble_physical_deck(
        compiled.plan, output_path,
        library_index_sha256=compiled.library_index_sha256,
        fact_store_path=compiled.fact_store_path,
        fact_store_sha256=compiled.fact_store_sha256,
        asset_manifest_path=compiled.asset_manifest_path,
        asset_manifest_sha256=compiled.asset_manifest_sha256,
        connective_copy_path=compiled.connective_copy_path,
        connective_copy_sha256=compiled.connective_copy_sha256,
        require_locked_authority=True,
        # LibreOffice is a portable opening/rendering check, not a Windows COM
        # dependency.  The legacy verifier requires these release checks when
        # a plan carries locked authority.
        require_libreoffice=True,
        max_output_size_bytes=33_941_179,
    )
    lineage = dict(compiled.lineage)
    # A failed physical verifier deliberately removes its candidate rather
    # than publishing it.  Preserve a compact, non-sensitive diagnostic so
    # an agent can repair the governed plan; never attempt to hash a file
    # that the verifier intentionally did not release.
    lineage["physical_report_status"] = report.status
    lineage["physical_checks"] = {
        "opc_integrity": report.opc_integrity.status,
        "editability": report.editability.status,
        "style_cluster": report.style_cluster_adherence.status,
        "authority": report.authority.status,
        "selection_authority": report.selection_authority.status,
        "source_residue": report.source_residue.status,
        "libreoffice": report.libreoffice.status,
        "size": report.size_check.status,
    }
    lineage["source_residue_summary"] = {
        "expected_slots": report.source_residue.governed_content_slot_count,
        "bound_slots": report.source_residue.governed_content_binding_count,
        "verified_slots": report.source_residue.verified_governed_content_count,
        "slot_mismatches": report.source_residue.governed_content_mismatch_count,
        "unauthorized_content": report.source_residue.unauthorized_content_count,
        "peer_group_mismatches": report.source_residue.peer_group_mismatch_count,
        "asset_slot_mismatches": report.source_residue.asset_slot_mismatch_count,
    }
    if report.status != "pass":
        lineage["status"] = "FAIL"
        lineage["qa"] = {
            "status": "not_run",
            "reason": "PHYSICAL_ASSEMBLY_FAILED",
        }
        return report, lineage
    lineage["output_sha256"] = _sha256_file(Path(output_path))
    qa = run_studio_qa(
        output_path, plan=compiled.plan, physical_report=report, lineage=lineage,
    )
    lineage["qa"] = qa.to_dict()
    if qa.status != "pass":
        lineage["status"] = "FAIL"
    return report, lineage
