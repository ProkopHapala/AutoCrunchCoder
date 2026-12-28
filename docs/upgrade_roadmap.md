# Upgrade Roadmap

Concrete ideas for modernizing or migrating selected parts of AutoCrunchCoder.

## 1. Symbolic math pipeline

Current: Maxima scripted via `pyCruncher/Maxima.py`
Modern option A: SymPy first, Maxima only for heavy CAS
Modern option B: Retain Maxima as a backend but wrap it in a clean Python module with JSON I/O

Target outcome:
- One command path: equation -> simplified -> numerical -> pyOpenCL kernel stub
- No more legacy multi-LLM agent scaffolding in this path

## 2. Paper QA / RAG

Current: `tests/RAG_retrival_*.py` with GeminiFlash/LangChain/Chroma
Modern option A: lightweight local retriever using current python libs only
Modern option B: delegate heavy lifting to modern MCP/document tools instead of custom agent wrappers

Target outcome:
- A small reusable template for local paper-QA on AFM/STM methods
- No deprecated provider-specific client code

## 3. GPU kernel prototyping

Current: `tests/test_pyOpenCL.py`, `tests/test_pyCUDA.py`, OpenCLBase.md
Modern option A: keep pyOpenCL guidance, drop pyCUDA if unused
Modern option B: evolve into a `kernel-from-symbolic` recipe plus small reference kernels

Target outcome:
- Short recipes for converting symbolic expressions into runnable OpenCL kernels
- No monolithic "AutoCruncher" runtime needed

## 4. Static analysis and codemaps

Current: `pyCruncher/*_analyzer.py`, `ctags_dependency.py`, tree-sitter helpers
Modern option A: reuse as inspiration for codemap generation in FireCore/ppafm
Modern option B: implement as separate scripts/tools outside this repo

Target outcome:
- Clear, lightweight codemap generation rather than full IDE-style analysis

## 5. Repo status

If these upgrades are adopted, AutoCrunchCoder becomes:
- primarily documentation and recipes
- a staging area for migrated snippets
- not a runnable monolithic application
