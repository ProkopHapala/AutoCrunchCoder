# AutoCrunchCoder Modernization Notes

Lightweight inventory and modernization notes for AutoCrunchCoder.
These notes are intentionally superficial; do not refactor code based on them without a separate plan.

## What this repo is

A older scientific-coding assistant scaffold combining:
- symbolic math via Maxima
- paper reading / RAG workflows
- OpenCL/CUDA prototyping helpers
- code analysis and documentation helpers
- modular design and testing docs

## Where these notes live

- `docs/modernization_notes.md` — this file
- `docs/legacy_inventory.md` — legacy/deprecated items with verdicts
- `docs/upgrade_roadmap.md` — concrete upgrade ideas grouped by topic
- `docs/future_use_cases.md` — how this repo can support current work

## Guiding principle

Keep this repo as a **reference and migration source**, not as an active runtime dependency.
If something is still useful, port it into current tooling instead of modernizing it in place.