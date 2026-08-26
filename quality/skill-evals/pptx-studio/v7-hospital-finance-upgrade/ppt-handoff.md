# HTML Visual Direction To Native PowerPoint Handoff

**Native owner:** pptx-studio / window-pptx
**Aspect ratio:** 16:9 (1920×1080 / LAYOUT_WIDE)
**Office compatibility target:** native-editable PPTX; no fidelity image slides

## Narrative

- Audience and decision: 某市中心医院院务会；获得立项并授权进入采购准备
- Core message: 月末结算已成瓶颈；统一数据底座可在 2026 年分阶段落地
- Slide sequence: cover → 汇报目录 → 四章（现状/方案/价值/执行）证据 → 收口
- Direction decision: **A 满版品牌** is locked for this eval. B and C remain alternatives for a later brief, not this pack.

## Why HTML was produced

Unlocked cover search under `energy_class=brand-fill` ranked a tax-reform isometric cover (`page_3ebf82435d91d9079b579c3e_001`) as fillable. That page is not hospital-safe. Lighthouse and other high-fill covers cannot complete the 14-beat cluster. The only feasible finance-safe cover remains `page_bd36c7594f4bc8680ee1917d_001` (writing-hand photograph). Photograph pixels cannot be recolored. HTML therefore locks the **energy and palette**, not the Office geometry.

## Visual System

- Semantic colors (Direction A): primary `#0F766E`, accent `#EA580C`, background `#F0FDFA`
- Fonts: keep each certified template face; do not degrade to 微软雅黑 / 等线
- Grid: native page geometry from the certified library; HTML is composition reference only
- Images: do not recolor photographs; do not import agriculture, qipao, or night-city as the quality look
- Motion-to-static: none; HTML player navigation is not imported

## Slide Inventory

| Slide | Purpose | Content | Visual Anchor | Native Editability Need | Reference Screenshot |
|---:|---|---|---|---|---|
| A1 | Cover direction | 立项汇报 / 财务运营数智化升级 / 中心医院 | Full primary field + orange slab | Native title + wordmark slots | html-direction/index.html#slide-1 |
| A2 | Body energy | 18% / 9.6 工作日 / 42% 工时 | Three solid brand modules | Native cards/table/process | html-direction/index.html#slide-2 |
| B1–B2 | Rejected for this eval | Same facts, restrained navy | Left navy bar, paper cards | Not used | slides 3–4 |
| C1–C2 | Rejected for this eval | Same facts, paper + orange | Editorial orange slab | Not used | slides 5–6 |

## Assets And Rights

| Asset | Source | License / Permission | Local Path | Required Treatment |
|---|---|---|---|---|
| Certified template pages | Private pptx-studio library | Operator-licensed | runtime catalog IDs | Restyle vectors only |
| HTML direction deck | This eval | Internal | `html-direction/index.html` | Preview only |

## Reconstruction Notes

- Effects that require native reinterpretation: HTML full-bleed primary/orange slabs → compiler `brand-fill` restyle on unlabeled large vectors
- Effects that must be omitted: isometric 3D people, tax-product chrome, night-city, fidelity raster slides
- Acceptable visual tolerance: cover photograph may stay greyscale; bodies must show locked teal and orange on modules
- Master, notes, chart, table, or template requirements: 14-beat page_assembly from the locked cluster

## Acceptance

- Native `.pptx` opens and remains editable.
- Fonts and fallbacks are verified in the target environment.
- Every slide is rendered and inspected by the PPT owner.
- HTML is reference evidence, not the final PowerPoint deliverable.
