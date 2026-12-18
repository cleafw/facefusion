# Architecture: Multilingual Support (en / zh)

Status: Accepted  
Scope: FaceFusion fork UI, CLI help, runtime messages  
Default language: `zh` (this fork)

## Context

FaceFusion already has a locale pool (`translator` + per-module `locales.py`), but `Language` is hard-coded to `'en'` only. Gradio component labels are resolved once at render time, so a mid-session language change cannot fully relabel the UI without rebuilding the Blocks tree.

## Decision Drivers

- Keep the existing `translator.get('dot.notation')` call sites unchanged
- Support Chinese and English with English fallback for missing keys
- Prefer config/CLI over hard-coded defaults
- Avoid Gradio label rewrite hacks that break across layouts

## ADRs

### ADR-001 — Extend Language and locale packs in place

- `Language = Literal['en', 'zh']`
- Keep `LOCALES` dict shape; add a `'zh'` sibling next to `'en'` in `facefusion/locales.py` and every processor `locales.py`
- Do not introduce a second translation library

### ADR-002 — Translator API and English fallback

- Add `set_language()` / `get_language()`
- `get()` resolves the current language first; if a key is missing and language is not `en`, fall back to `en`
- Missing keys still return `None` (existing behavior)

### ADR-003 — Language resolution order

1. CLI `--language`
2. `facefusion.ini` → `[misc] language`
3. Default `zh` (fork default)

Bootstrap language **before** `create_program()` so CLI `--help` strings use the chosen language.

### ADR-004 — Gradio language control + restart

- Add a Language dropdown in the About area (all layouts)
- On change: persist to `[misc] language` in the active config file, update state, then restart the process with the same argv so labels rebuild cleanly
- No partial mid-session label patching

### ADR-005 — State and choices

- Add `language` to `StateKey` / `State`
- Expose `facefusion.choices.languages` from `get_args(Language)`

## Non-Goals

- Additional languages beyond en/zh in this iteration
- Dynamic Gradio label hot-swap without restart
- Translating model names / technical choice values

## Verification

- Start with `language = zh` → Chinese UI labels and log messages
- Switch to English in UI → process restarts → English UI
- Missing zh key falls back to English string
