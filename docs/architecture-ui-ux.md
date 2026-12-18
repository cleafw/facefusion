# Architecture: Default Page UI / UX

Status: Accepted for labels, help, and the first-run guide. The three-column layout in ADR-005 is superseded by [architecture-shell-nav.md](architecture-shell-nav.md).  
Scope: FaceFusion fork default Gradio layout  
Default language: `zh` (this fork)

## Context

The default page is a Gradio 5 three-column layout. Processor checkboxes used raw module ids (`face_swapper`), help was CLI-only, and a first-time user had no short path from “upload a face” to “press Start”. Source upload already accepts multiple files.

This round serves a Chinese beginner who wants a first swap in about five minutes. It does not rewrite the processor pipeline, add a multi-face fusion algorithm, or rebuild webcam, jobs, or benchmark.

## Decision Drivers

- Keep job keys and processor state as English module ids
- Stay inside Gradio 5 (`info=`, tuple `choices`, `Accordion`, `Markdown`)
- Keep the existing three-column skeleton so event wiring stays intact
- Keep the current red primary action; do not restyle the product as cream/terracotta or purple neon

## ADRs

### ADR-001 — Display names and state keys stay separate

- Checkbox `choices` are `(localized label, module id)` tuples, for example `("换脸 — 把源脸换上去", "face_swapper")`
- `value`, `state_manager` item `processors`, and job step keys remain English module ids
- Labels live in `uis.processor_labels.*`. A missing label falls back to the module id
- Choice order is unchanged: selected processors first, then the rest of the installed modules

### ADR-002 — Help is Gradio `info=`, plus one live Markdown note

- Short help is the component `info=` string, shown under the label. Do not add custom question-mark icons
- Gradio 5.50 `File` and `Image` do not accept `info=`. Source, target, and preview use a one-line Markdown caption instead. Text, dropdown, slider, and checkbox controls use `info=`
- High-frequency controls (source, target, processors, preview, face selector, enhancer, age) have beginner copy
- Other visible controls get one short sentence. Obscure sliders, such as every face-editor axis, stay unlabeled
- Face-swapper model pros and cons are **not** a fixed `info` string. A Markdown block under the model dropdown updates on `.change`, using `help.models.<model id>` in the face_swapper locales
- Pixel boost and weight keep a static one-line `info`. Weight `0.5` is the neutral swap

### ADR-003 — First-run guide is an accordion, not a wizard

- `tutorial.py` renders a “第一次使用” accordion (four steps) and a “名词” accordion
- The glossary starts closed
- `[uis] show_guide` controls whether the four-step accordion starts open. Missing or empty means open
- “知道了” writes `show_guide = false` to the active config file and collapses the accordion. The guide stays available
- No forced wizard, and no full-page rebuild for this control
- Language still changes only through the existing restart path

### ADR-004 — Multiple source files are explained, not redesigned

- `source.py` already uses `file_count = 'multiple'`
- Copy states that one clear source face is the normal case, and that several source files map to several people in the target
- Several files do not blend into a more accurate single face
- No change to face selection or swap math

### ADR-005 — Layout and visual scope

- Keep column scales 4 / 4 / 7
- Center column order: tutorial, source, target, output, start
- Left column: processors and the active processor options, then a closed “高级设置” accordion (workflow, execution, download, memory, temp frames, output options)
- Right column: preview and face selector, then a closed “进阶：检测与蒙版” accordion
- Spacing and Chinese type size stay tightened in `uis/core.py`. The red primary is superseded by the evidlane light/dark theme in `docs/architecture-download-theme.md`
- Page-specific rules live under `.default-layout` in `overrides.css` so webcam, jobs, and benchmark are not restyled
- Rejected: cream background with terracotta accents, purple neon, and a 3:5:4 column rebuild

## Non-Goals

- React rewrite or hot-swapped labels without restart
- Webcam, jobs, and benchmark information architecture
- A new multi-image fusion algorithm
- Long help on every cold slider
- Translating model ids or selector mode values (`many`, `one`, `reference`)

## Verification

- Default page processor rows show Chinese labels; the checkbox value is still `face_swapper` and the other English module ids
- Tutorial and glossary render. Dismissing the tutorial writes `[uis] show_guide = false`
- Source help says multiple files are for multiple people
- Changing the face-swapper model changes the Markdown note
- Advanced settings and the face-detection accordion start closed
- Webcam, jobs, and benchmark layouts still mount
