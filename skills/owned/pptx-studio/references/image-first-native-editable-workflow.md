# Image-first, native-editable PPTX

Use this path when the locked brief sets `visual_source: image-first` (product or brand intro, or any deck whose look is not yet accepted). It does not replace certified-template retrieval. It does not freeze a case palette into the Skill.

## Why this path exists

Generic PPT skills often win on a still and lose on the Office file (full-page PNG, uneditable text). Template-only paths can ship a feasible mix and still look like the last accepted pack. This path keeps both bars: inspected stills at locked geometry, then a native-editable rebuild.

## Pipeline

```text
facts + official assets
→ outline / copy
→ style stills (cover, directory, one chapter, one evidence grammar)
→ operator accepts those stills
→ remaining stills
→ native editable PPTX rebuild
→ render the PPTX at 1920×1080 and inspect against accepted stills
```

Gates, in order:

1. **Facts.** Every visible claim has a source ID. No presenter-built-the-repo voice unless the brief says so.
2. **Assets.** Manifest roles: `strict_identity`, `strict_evidence`, `style_reference`, `generated_illustration`. Record `max_occurrences_per_slide`, `recolor_allowed`, `source_url`, `source_commit`, `trademark_note`.
3. **Identity.** Official marks are original files. Cover/closing lockups are one artwork. Body headers default to zero logos unless the brief allows one occurrence.
4. **Stills.** Generate 16:9 stills with the session image tool. Geometry is 1920×1080 unless the brief says otherwise. HTML or Playwright captures of *our* slides are not stills. Do not treat Codex-style full-bleed raster PPTX assembly as the client file.
5. **Page types.** Cover, directory, and chapter pages are complete slides. A masthead strip on a body page is a fail. Inspect the image; CSS/DOM/mix-count is not a visual pass.
6. **Accept.** Stop after cover / 目录 / 章节 / first evidence grammar until the operator accepts. Then batch the rest.
7. **Rebuild.** Native text, shapes, connectors, cards. Insert official logos and screenshots as original files. Zero full-page PNG slides. Adjacent evidence pages must not clone the same skeleton.
8. **QA.** Open the PPTX, render 1920×1080 proofs, inspect every page against accepted stills, check overflow, crop, fonts, identity leaks, and editability.

## Stage pages and evidence pages are different systems

An accepted cover proves the brand direction, not a universal page skeleton.
Before generating stills, classify every beat:

- `stage`: cover, directory, section divider, closing. It may use sparse
  billboard typography, an asymmetric brand field, and a decorative
  illustration.
- `evidence`: all content pages. It uses assertion/evidence, diagram-isotype,
  product-proof, chart, table, sequence, topology, comparison, or another
  semantic family selected from the content relationship.

The two systems share palette, type family, icon family, footer, and spacing
tokens. They do **not** share geometry. Never propagate a cover's large angled
brand field, giant type, or decorative 3D illustration into evidence pages
when it removes the space needed for content. Conversely, do not turn the
directory or section divider into a stack of evidence cards.

Generate and accept at least one `stage` still and one representative
`evidence` still. A deck is not direction-accepted if only the cover looks
right.

## Absorb / reject (Codex-style image pipelines)

Absorb: outline → style stills → sample approval → per-slide jobs; `deck_context` / `local_context`; strict asset vs style-only reference; do not redraw required figures; layout varies by page role.

Reject: full-slide bitmap PPTX as delivery; HTML of our slides as visual source of truth; a second PPT Skill; freezing one eval palette as the Skill default skin.

## BrandSpec additions

When this path is on, BrandSpec/asset entries should carry:

- `strict_identity` | `strict_evidence` | `style_reference` | `generated_illustration`
- `max_occurrences_per_slide`
- `recolor_allowed`
- `source_url` / `source_commit`
- `trademark_note` when the mark is not the presenter's

Unknown roles fail closed. A full-slide raster is never an editable deliverable.

## Quality bar

- Duplicate header logos: 0
- Identity leaks from a prior case (university, wrong product, fake SOTA): 0 in the active tree
- Redrawn official logos or official screenshots: 0
- Visible facts with source: 100%
- Titles/body/architecture native-editable: 100%
- Full-page PNG slides: 0
- Every page inspected at locked geometry
