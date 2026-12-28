# Examples Migration Tracker

## 1. Agent Examples (`examples/agents/`)

### LLM Provider Examples
- [ ] `tests/test_DeepSeek.py` -> `examples/agents/deepseek_basic.py`
- [ ] `tests/test_DeepSeek_FIM.py` -> `examples/agents/deepseek_fim.py`
- [ ] `tests/test_DeepSeek_JSON.py` -> `examples/agents/deepseek_json.py`
- [ ] `tests/test_DeepSeek_Tools.py` -> `examples/agents/deepseek_tools.py`
- [ ] `tests/test_GoogleAI.py` -> `examples/agents/google_basic.py`
- [ ] `tests/test_GoogleAI_Tools.py` -> `examples/agents/google_tools.py`
- [ ] `tests/test_Groq.py` -> `examples/agents/groq_basic.py`
- [ ] `tests/test_Groq_Tools.py` -> `examples/agents/groq_tools.py`

### LMStudio Examples
- [ ] `tests/LMstudio_agents.py` -> `examples/agents/lmstudio_agents.py`
- [ ] `tests/LMstudio_client.py` -> `examples/agents/lmstudio_client.py`
- [ ] `tests/LMstudio_simple.py` -> `examples/agents/lmstudio_simple.py`
- [ ] `tests/test_LMstutio.py` -> `examples/agents/lmstudio_basic.py`

### Agent Analysis
- [ ] `tests/test_LLM_Agent.py` -> `examples/agents/llm_agent_basic.py`
- [ ] `tests/test_agent_analysis.py` -> `examples/agents/agent_analysis.py`

## 2. Code Analysis Examples (`examples/code_analysis/`)

### CTags Examples
- [ ] `tests/test_ctags.py` -> `examples/code_analysis/ctags_basic.py`
- [ ] `tests/analyze_dependencies.py` -> `examples/code_analysis/ctags_dependencies.py`
- [ ] `tests/test_dependency_graph.py` -> `examples/code_analysis/dependency_graph.py`

### Tree-sitter Examples
- [ ] `tests/test_tree_sitter.py` -> `examples/code_analysis/tree_sitter_basic.py`
- [ ] `tests/test_dependency_graph_tree_sitter.py` -> `examples/code_analysis/tree_sitter_deps.py`
- [ ] `tests/test_dependency_graph_tree_sitter_deps.py` -> `examples/code_analysis/tree_sitter_deps_analysis.py`

### Type Analysis
- [ ] `tests/test_cpp_type_analyzer.py` -> `examples/code_analysis/cpp_type_analysis.py`
- [ ] `tests/test_python_type_analyzer.py` -> `examples/code_analysis/python_type_analysis.py`
- [ ] `tests/test_python_imports.py` -> `examples/code_analysis/python_imports.py`

### Code Generation & Documentation
- [ ] `tests/test_GenerateErrorCode.py` -> `examples/code_analysis/error_code_gen.py`
- [ ] `tests/test_documenter.py` -> `examples/code_analysis/documenter_basic.py`
- [ ] `tests/test_documenter_md.py` -> `examples/code_analysis/documenter_markdown.py`

### Code Analysis
- [x] `file_summarization.py`: Source code analysis and summarization using LLMs (migrated from `test_sumarize_files.py`)

## 3. Scientific Computing Examples (`examples/scientific/`)

### Computer Algebra System (CAS)
- [x] `tests/test_pymaxima.py` -> `examples/scientific/slater_orbital_integration.py`
- [x] `tests/test_maxima_derivs.py` -> `examples/scientific/maxima_derivatives.py`
- [ ] `tests/test_gen_math.py` -> `examples/scientific/math_generation.py`

### GPU Computing
- [x] `tests/test_pyCUDA.py` -> `examples/scientific/cuda_nbody.py`
- [x] `tests/test_pyOpenCL.py` -> `examples/scientific/opencl_nbody.py`

### Force Field Examples
- [ ] `tests/test_coder_forcefield.py` -> `examples/scientific/code_forcefield.py`

## 4. Knowledge Management Examples (`examples/knowledge/`)

### RAG Examples
- [x] `tests/RAG_retrival_DeepSeek.py` -> `examples/knowledge/rag_deepseek.py`
- [ ] `tests/RAG_retrival_GeminiFlash.py` -> `examples/knowledge/rag_gemini.py`
- [x] `tests/RAG_retrival_GeminiFlash_chroma.py` -> `examples/knowledge/rag_gemini_chroma.py`
- [ ] `tests/RAG_retrival_langchain_openai.py` -> `examples/knowledge/rag_langchain_openai.py`
- [x] `tests/ingest_langchain_ollama.py` -> `examples/knowledge/ingest_chroma.py`

### Document Processing
- [x] `tests/test_pdf_text.py` -> `examples/knowledge/pdf_extraction.py`
- [x] `tests/test_sumarize_pdfs.py` -> `examples/knowledge/pdf_summarization.py`
- [ ] `tests/test_sumarize_pdfs_new.py` -> `examples/knowledge/pdf_summarization_v2.py`
- [x] `tests/test_sumarize_files.py` -> `examples/knowledge/file_summarization.py`
- [ ] `tests/test_sumarize_files_SSE.py` -> `examples/knowledge/file_summarization_sse.py`
- [ ] `tests/test_sumarize_files_f90.py` -> `examples/knowledge/fortran_summarization.py`

### Bibliography Management
- [x] `tests/test_bibtex.py` -> `examples/knowledge/bibtex_classification.py`
- [ ] `tests/test_bibtex2.py` -> `examples/knowledge/bibtex_advanced.py`

## Migration Progress

- Total Examples to Migrate: 42
- Completed: 11
- Remaining: 31

## Migration Strategy

1. Each example will be migrated to use the new `pyCruncher2` module structure
2. Examples will be enhanced with:
   - Proper documentation and docstrings
   - Clear organization and function separation
   - Type hints where appropriate
   - Better error handling
   - Command-line interface where useful

## Notes

- Some examples might need to be merged if they cover very similar functionality
- Each example should be standalone and runnable
- Examples should include sample output or expected results in comments
- Consider adding requirements.txt for each major category if they need specific dependencies
