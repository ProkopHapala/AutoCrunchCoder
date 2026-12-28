# Migration Tracker for pyCruncher2

## Progress Overview
- [ ] Phase 1: Initial Structure Setup
- [ ] Phase 2: Module Migration
- [ ] Phase 3: Test Migration
- [ ] Phase 4: Documentation Migration

## Phase 1: Initial Structure Setup
- [ ] Create `pyCruncher2/` directory
- [ ] Create `tests2/` directory
- [ ] Set up `pyproject.toml`
- [ ] Create all necessary `__init__.py` files

## Phase 2: Module Migration

### Agents Module (`pyCruncher2/agents/`)
- [ ] Copy base agent class:
  - [ ] `pyCruncher/Agent.py` → `pyCruncher2/agents/base.py`
- [ ] Copy and adapt agent implementations:
  - [ ] `tests/ingest_langchain_ollama.py` → `pyCruncher2/agents/ollama.py`
  - [ ] `pyCruncher/AgentOpenAI.py` → `pyCruncher2/agents/openai.py`
  - [ ] `pyCruncher/AgentGoogle.py` → `pyCruncher2/agents/google.py`
  - [ ] `pyCruncher/AgentDeepSeek.py` → `pyCruncher2/agents/deepseek.py`
  - [ ] `pyCruncher/AgentAnthropic.py` → `pyCruncher2/agents/anthropic.py`

Note: Each agent implementation will need to be adapted to use the new base agent interface and updated import paths.

### Code Analysis Module (`pyCruncher2/code_analysis/`)
- [ ] Copy and adapt parser implementations:
  - [ ] `pyCruncher/ctags.py` → `pyCruncher2/code_analysis/parsers/ctags.py`
  - [ ] `pyCruncher/ctags_dependency.py` → `pyCruncher2/code_analysis/parsers/ctags_dependency.py`
  - [ ] `pyCruncher/tree_sitter_utils.py` → `pyCruncher2/code_analysis/parsers/tree_sitter.py`
- [ ] Copy and adapt analyzers:
  - [ ] `pyCruncher/python_type_analyzer.py` → `pyCruncher2/code_analysis/analyzers/python.py`
  - [ ] `tests/test_python_type_analyzer.py` → `pyCruncher2/code_analysis/analyzers/python_test.py`

Note: The ctags implementations will need to be consolidated and redundant code removed. The tree-sitter implementation may need path updates for grammar files.

### Scientific Module (`pyCruncher2/scientific/`)
- [ ] Copy and adapt CAS integration:
  - [ ] `pyCruncher/Maxima.py` → `pyCruncher2/scientific/cas/maxima.py`
  - [ ] `pyCruncher/tools.py` → `pyCruncher2/scientific/cas/maxima_tools.py`
  - [ ] `pyCruncher/code_derivs.py` → `pyCruncher2/scientific/cas/code_derivs.py`
  - [ ] `tests/test_maxima_derivs.py` → `tests2/unit/scientific/cas/test_maxima_derivs.py`
  - [ ] `tests/test_pymaxima.py` → `tests2/unit/scientific/cas/test_maxima.py`
- [ ] Copy and adapt GPU utilities:
  - [ ] `tests/test_pyCUDA.py` → `pyCruncher2/scientific/gpu/cuda.py`
  - [ ] `tests/nbody.cu` → `pyCruncher2/scientific/gpu/kernels/nbody.cu`
  - [ ] `tests/test_pyOpenCL.py` → `pyCruncher2/scientific/gpu/opencl.py`

Note: 
- GPU implementations need to be generalized beyond test cases
- CUDA kernel files should be moved to a dedicated kernels directory
- Maxima tools need to be consolidated and organized by functionality

### Knowledge Module (`pyCruncher2/knowledge/`)
- [ ] Copy and adapt paper processing:
  - [ ] `tests/test_sumarize_pdfs_new.py` → `pyCruncher2/knowledge/papers/pdf.py`
  - [ ] `pyCruncher/bib_utils.py` → `pyCruncher2/knowledge/papers/bib.py`
  - [ ] `pyCruncher/file_utils.py` → `pyCruncher2/knowledge/papers/file_utils.py`
- [ ] Copy and adapt RAG implementations:
  - [ ] `tests/ingest_langchain_ollama.py` → `pyCruncher2/knowledge/rag/ollama.py`
  - [ ] `tests/ingest_langchain.py` → `pyCruncher2/knowledge/rag/huggingface.py`
  - [ ] `tests/RAG_retrival_GeminiFlash_chroma.py` → `pyCruncher2/knowledge/rag/gemini.py`
  - [ ] `tests/test_sumarize_files_SSE.py` → `pyCruncher2/knowledge/rag/embeddings.py`
- [ ] Copy and adapt vector store integrations:
  - [ ] Create `pyCruncher2/knowledge/store/chroma.py` (consolidate from RAG implementations)
  - [ ] Create `pyCruncher2/knowledge/store/base.py` (new abstract interface)

Note:
- RAG implementations need to be consolidated and share common interfaces
- File utilities should be moved to common utils if used across modules
- Vector store implementations should be abstracted behind common interface

## Phase 3: Test Migration

### Unit Tests (`tests2/unit/`)
- [ ] Create test structure matching package structure
- [ ] Copy and adapt agent tests:
  - [ ] Create `tests2/unit/agents/test_base.py` (new)
  - [ ] Create `tests2/unit/agents/test_ollama.py` (from `tests/ingest_langchain_ollama.py`)
  - [ ] Create `tests2/unit/agents/test_openai.py` (new)
  - [ ] Create `tests2/unit/agents/test_google.py` (new)
- [ ] Copy and adapt code analysis tests:
  - [ ] Create `tests2/unit/code_analysis/parsers/test_ctags.py` (new)
  - [ ] Create `tests2/unit/code_analysis/parsers/test_tree_sitter.py` (new)
  - [ ] Move `tests/test_python_type_analyzer.py` → `tests2/unit/code_analysis/analyzers/test_python.py`
- [ ] Copy and adapt scientific tests:
  - [ ] Move `tests/test_maxima_derivs.py` → `tests2/unit/scientific/cas/test_derivs.py`
  - [ ] Move `tests/test_pymaxima.py` → `tests2/unit/scientific/cas/test_maxima.py`
  - [ ] Move `tests/test_pyCUDA.py` → `tests2/unit/scientific/gpu/test_cuda.py`
  - [ ] Move `tests/test_pyOpenCL.py` → `tests2/unit/scientific/gpu/test_opencl.py`
- [ ] Copy and adapt knowledge tests:
  - [ ] Move `tests/test_sumarize_pdfs_new.py` → `tests2/unit/knowledge/papers/test_pdf.py`
  - [ ] Create `tests2/unit/knowledge/papers/test_bib.py` (new)
  - [ ] Create `tests2/unit/knowledge/rag/test_ollama.py` (from `tests/ingest_langchain_ollama.py`)
  - [ ] Create `tests2/unit/knowledge/rag/test_huggingface.py` (from `tests/ingest_langchain.py`)
  - [ ] Create `tests2/unit/knowledge/rag/test_gemini.py` (from `tests/RAG_retrival_GeminiFlash_chroma.py`)
  - [ ] Create `tests2/unit/knowledge/store/test_chroma.py` (new)

### Integration Tests (`tests2/integration/`)
- [ ] Create workflow test directory:
  - [ ] Create `tests2/integration/workflow/test_code_generation.py` (new)
  - [ ] Create `tests2/integration/workflow/test_paper_analysis.py` (new)
- [ ] Create cross-module test directory:
  - [ ] Create `tests2/integration/cross_module/test_agent_rag.py` (new)
  - [ ] Create `tests2/integration/cross_module/test_scientific_analysis.py` (new)

### Benchmarks (`tests2/benchmarks/`)
- [ ] Create benchmark structure:
  - [ ] Create `tests2/benchmarks/bench_embeddings.py` (new)
  - [ ] Create `tests2/benchmarks/bench_parsing.py` (new)
  - [ ] Create `tests2/benchmarks/bench_gpu.py` (new)

Note:
- New test files need to be created for components that don't have explicit tests yet
- Integration tests will focus on cross-module functionality
- Benchmarks will measure performance of critical operations

## Phase 4: Documentation Migration

### Vision Documents
- [ ] Create module-specific vision documents:
  - [ ] Create `docs/vision/agents.md` (new)
  - [ ] Create `docs/vision/code_analysis.md` (new)
  - [ ] Create `docs/vision/scientific.md` (new)
  - [ ] Create `docs/vision/knowledge.md` (new)
  - [ ] Update `docs/vision/repository_mapper_vision.md` to reflect new structure

### Specification Documents
- [ ] Create interface specifications:
  - [ ] Create `docs/spec/agents/base_agent.md` (new)
  - [ ] Create `docs/spec/agents/provider_integration.md` (new)
  - [ ] Create `docs/spec/code_analysis/parser_spec.md` (new)
  - [ ] Create `docs/spec/scientific/cas_integration.md` (new)
  - [ ] Create `docs/spec/knowledge/rag_spec.md` (new)
  - [ ] Create `docs/spec/knowledge/vector_store_spec.md` (new)
- [ ] Create API documentation:
  - [ ] Create `docs/spec/api/agents.md` (new)
  - [ ] Create `docs/spec/api/code_analysis.md` (new)
  - [ ] Create `docs/spec/api/scientific.md` (new)
  - [ ] Create `docs/spec/api/knowledge.md` (new)
- [ ] Create configuration specifications:
  - [ ] Create `docs/spec/config/agent_config.md` (new)
  - [ ] Create `docs/spec/config/parser_config.md` (new)
  - [ ] Create `docs/spec/config/gpu_config.md` (new)
  - [ ] Create `docs/spec/config/rag_config.md` (new)

### Status Documents
- [ ] Create module-specific status trackers:
  - [ ] Create `docs/status/module_status/agents_status.md` (new)
  - [ ] Create `docs/status/module_status/code_analysis_status.md` (new)
  - [ ] Create `docs/status/module_status/scientific_status.md` (new)
  - [ ] Create `docs/status/module_status/knowledge_status.md` (new)
- [ ] Create implementation progress reports:
  - [ ] Create `docs/status/progress/phase1_structure.md` (new)
  - [ ] Create `docs/status/progress/phase2_modules.md` (new)
  - [ ] Create `docs/status/progress/phase3_tests.md` (new)
  - [ ] Create `docs/status/progress/phase4_docs.md` (new)
- [ ] Update existing status documents:
  - [ ] Update `docs/status/implementation_mapping.md` to reflect new structure
  - [ ] Update `docs/status/repository_mapper_status.md` to reflect new structure

### Example Documentation
- [ ] Create usage examples:
  - [ ] Create `docs/examples/agent_examples.md` (new)
  - [ ] Create `docs/examples/code_analysis_examples.md` (new)
  - [ ] Create `docs/examples/scientific_examples.md` (new)
  - [ ] Create `docs/examples/knowledge_examples.md` (new)
- [ ] Create integration examples:
  - [ ] Create `docs/examples/workflow_examples.md` (new)
  - [ ] Create `docs/examples/cross_module_examples.md` (new)

Note:
- All documentation should follow consistent formatting and style
- Examples should include both basic and advanced use cases
- Configuration docs should detail all available options
- Status documents should be regularly updated during migration

## Notes
- Original files will remain untouched in their current locations
- Each file will be copied and adapted to fit the new structure
- All imports will be updated to reflect new package structure
- New tests will be created as needed
- Documentation will be updated incrementally

## Progress Updates
(Add dates and progress updates here as migration proceeds)

## Current Focus
- Setting up initial directory structure
- Creating base interfaces
- Starting with knowledge module migration (most active development area)

## Next Steps
1. Create basic directory structure
2. Set up package configuration
3. Begin with knowledge module migration
4. Add unit tests for migrated components
