# Hermes Modernization Notes

Lightweight inventory and modernization notes for AutoCrunchCoder, written from the perspective of the Hermes agent setup.
These notes are intentionally superficial; do not refactor code based on them without a separate plan.

## What this repo is

Older scientific-coding assistant scaffold combining:
- symbolic math via Maxima
- paper reading / RAG workflows
- OpenCL/CUDA prototyping helpers
- code analysis and documentation helpers
- modular design and testing docs

## Where these notes live

- `docs/hermes_modernization_notes.md` — this file
- Supporting notes were consolidated here from older multi-file layout

## Guiding principle

Keep this repo as a reference and migration source, not as an active runtime dependency.
If something is still useful, port it into current tooling instead of modernizing it in place.

## Legacy inventory

| Path / Area | Status | Recommendation |
|---|---|---|
| `pyCruncher/Agent*.py` (OpenAI/Google/DeepSeek/Anthropic) | Legacy | Deprecated in place. Keep as reference only. |
| `pyCruncher/ToolScheme.py` | Legacy | Superseded by Hermes skills/tools. |
| `molecule_renderer/server.py` | Legacy / niche | Port useful pieces if needed; otherwise archive. |
| `prokop-bot/` | Legacy | Keep as archive of UI/chatbot experiments. |
| `tests/RAG_retrival_*` | Still useful | Good reference for lightweight local RAG; modernize separately if needed. |
| `doc/MCP_*` | Mixed | Still conceptually valid; tooling around MCP has matured since this was written. |
| `cpp/` and related analyzer code | Mixed | Some ideas still good; prefer current FireCore/SurfMol stack. |
| `Maxima/` and Maxima integration | Niche but useful | Keep/revive only if Maxima becomes part of active workflow again. |
| `doc/OpenCLBase.md`, `doc/NumIntegrationCL.md` | Still useful | Still relevant to pyOpenCL prototyping. |
| `docs/reorganization_plan.md` | Mixed | Useful for architectural thinking; many ideas are already implemented elsewhere. |

## Upgrade roadmap

### 1. Symbolic math pipeline
Current: Maxima scripted via `pyCruncher/Maxima.py`
Modern option A: SymPy first, Maxima only for heavy CAS
Modern option B: Retain Maxima as backend but wrap it in clean Python module with JSON I/O
Target: One command path: equation -> simplified -> numerical -> pyOpenCL kernel stub

### 2. Paper QA / RAG
Current: `tests/RAG_retrival_*.py` with GeminiFlash/LangChain/Chroma
Modern option A: lightweight local retriever using current python libs only
Modern option B: delegate heavy lifting to modern MCP/document tools instead of custom agent wrappers
Target: Small reusable template for local paper-QA on AFM/STM methods

### 3. GPU kernel prototyping
Current: `tests/test_pyOpenCL.py`, `tests/test_pyCUDA.py`, `doc/OpenCLBase.md`
Modern option A: keep pyOpenCL guidance, drop pyCUDA if unused
Modern option B: evolve into a `kernel-from-symbolic` recipe plus small reference kernels
Target: Short recipes for converting symbolic expressions into runnable OpenCL kernels

### 4. Static analysis and codemaps
Current: `pyCruncher/*_analyzer.py`, `ctags_dependency.py`, tree-sitter helpers
Modern option A: reuse as inspiration for codemap generation in FireCore/ppafm
Modern option B: implement as separate scripts/tools outside this repo
Target: Lightweight codemap generation rather than full IDE-style analysis

## Future use cases

### Active possible uses
1. Symbolic derivation starter pack — Maxima/SymPy equation recipes for force-field expressions, AFM formulas, and transport relations
2. GPU prototyping patterns — OpenCLBase.md and NumIntegrationCL.md as onboarding docs for pyOpenCL work
3. Local paper-QA template — RAG scripts as a clear local example of paper ingestion for AFM/STM methods
4. Codebase archaeology — historical reference when merging student branches or refactoring large systems

### Not recommended future uses
- Full automatic code generation runtime
- Central “one agent to rule them all” architecture
- Wet-lab or biology-focused extensions
